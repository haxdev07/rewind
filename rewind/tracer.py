"""Run a script under sys.settrace and record only what changed at each step."""
import ast
import os
import sys
import types

SKIP = (types.ModuleType, types.FunctionType, type)
MAX_REPR = 120


def _show(value):
    try:
        text = repr(value)
    except Exception:
        text = "<unprintable>"
    return text if len(text) <= MAX_REPR else text[:MAX_REPR] + "..."


def _snapshot(frame):
    return {name: _show(value) for name, value in list(frame.f_locals.items())
            if not name.startswith(("__", ".")) and not isinstance(value, SKIP)}


def _names_by_line(source):
    """Variable names mentioned on each line, used to link causes."""
    names = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Name):
            names.setdefault(node.lineno, set()).add(node.id)
    return names


class Tracer:
    def __init__(self, path, source, max_steps=5000):
        self.path = path
        self.names = _names_by_line(source)
        self.max_steps = max_steps
        self.steps = []      # {line, func, changes: [change ids]}
        self.changes = []    # {step, line, frame, name, value, causes}
        self.frames = {}     # live frame -> state
        self.frame_count = 0
        self.truncated = False

    def trace(self, frame, event, arg):
        if frame.f_code.co_filename != self.path:
            return None
        if len(self.steps) >= self.max_steps:
            self.truncated = True
            return None
        if event == "call":
            self._enter(frame)
        elif frame in self.frames:
            state = self.frames[frame]
            self._record(frame, state)
            if event == "line":
                state["line"] = frame.f_lineno
                self.steps.append({"line": frame.f_lineno,
                                   "func": frame.f_code.co_name, "changes": []})
            elif event == "return":
                caller = self.frames.get(frame.f_back)
                if caller:  # hand the return line's causes to the caller
                    caller["returned"] += self._causes(state, state["line"])
                del self.frames[frame]
        return self.trace

    def _enter(self, frame):
        self.frame_count += 1
        state = {"id": self.frame_count, "line": None, "seen": {}, "last": {},
                 "returned": []}
        self.frames[frame] = state
        caller = self.frames.get(frame.f_back)
        if not caller or not self.steps:
            return
        # Arguments are caused by the variables on the calling line.
        causes = self._causes(caller, caller["line"])
        for name, value in _snapshot(frame).items():
            self._add(state, name, value, frame.f_lineno, causes)

    def _causes(self, state, line):
        return [state["last"][n] for n in sorted(self.names.get(line, ()))
                if n in state["last"]]

    def _record(self, frame, state):
        """Credit any differences to the line this frame ran last."""
        if state["line"] is None:
            return
        causes = self._causes(state, state["line"]) + state["returned"]
        state["returned"] = []
        for name, value in _snapshot(frame).items():
            if state["seen"].get(name) != value:
                self._add(state, name, value, state["line"], causes)

    def _add(self, state, name, value, line, causes):
        cid = len(self.changes)
        step = len(self.steps) - 1
        self.changes.append({"step": step, "line": line, "frame": state["id"],
                             "name": name, "value": value, "causes": causes})
        self.steps[step]["changes"].append(cid)
        state["seen"][name] = value
        state["last"][name] = cid


def trace_file(path, max_steps=5000):
    path = os.path.abspath(path)
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    tracer = Tracer(path, source, max_steps)
    code = compile(source, path, "exec")
    error = None
    old_path = sys.path[:]
    sys.path.insert(0, os.path.dirname(path))
    try:
        sys.settrace(tracer.trace)
        exec(code, {"__name__": "__main__", "__file__": path})
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        sys.settrace(None)
        sys.path[:] = old_path
    return {"file": os.path.basename(path), "source": source.splitlines(),
            "steps": tracer.steps, "changes": tracer.changes,
            "error": error, "truncated": tracer.truncated}
