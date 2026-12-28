"""Run a script under sys.settrace and keep what changed in the last N steps."""
import ast
import os
import sys
import types
from collections import deque

from .summary import show

SKIP = (types.ModuleType, types.FunctionType, type)


def _snapshot(frame):
    return {name: show(value) for name, value in list(frame.f_locals.items())
            if name != "_" and not name.startswith(("__", "."))
            and not isinstance(value, SKIP)}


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
        self.steps = deque()  # {line, frame, stack, changes, ended}
        self.changes = {}     # id -> {line, frame, name, value, causes}
        self.base = {}        # (frame, name) -> newest change older than the window
        self.frames = {}      # live frame -> state
        self.funcs = {}       # frame id -> function name
        self.frame_count = 0
        self.change_count = 0
        self.dropped = 0

    def trace(self, frame, event, arg):
        if frame.f_code.co_filename != self.path:
            return None
        if event == "call":
            self._enter(frame)
        elif frame in self.frames:
            state = self.frames[frame]
            self._record(frame, state)
            if event == "line":
                state["line"] = frame.f_lineno
                self._step(frame, state)
            elif event == "return":
                caller = self.frames.get(frame.f_back)
                if caller:  # hand the return line's causes to the caller
                    caller["returned"] += self._causes(state, state["line"])
                if self.steps:
                    self.steps[-1]["ended"].append(state["id"])
                del self.frames[frame]
        return self.trace

    def _step(self, frame, state):
        stack = []
        while frame is not None:
            if frame in self.frames:
                stack.append(self.frames[frame]["id"])
            frame = frame.f_back
        self.steps.append({"line": state["line"], "frame": state["id"],
                           "stack": stack[::-1], "changes": [], "ended": []})
        while len(self.steps) > self.max_steps:
            self._drop_oldest()

    def _drop_oldest(self):
        """Fold the oldest step into the base values, so memory stays bounded."""
        old = self.steps.popleft()
        self.dropped += 1
        for cid in old["changes"]:
            change = self.changes[cid]
            key = (change["frame"], change["name"])
            if key in self.base:
                del self.changes[self.base[key]]
            self.base[key] = cid
        if old["ended"]:
            ended = set(old["ended"])
            for key in [k for k in self.base if k[0] in ended]:
                del self.changes[self.base.pop(key)]

    def _enter(self, frame):
        self.frame_count += 1
        state = {"id": self.frame_count, "line": None, "seen": {}, "last": {},
                 "returned": []}
        self.frames[frame] = state
        self.funcs[state["id"]] = frame.f_code.co_name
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
        cid = self.change_count
        self.change_count += 1
        self.changes[cid] = {"line": line, "frame": state["id"], "name": name,
                             "value": value, "causes": causes}
        self.steps[-1]["changes"].append(cid)
        state["seen"][name] = value
        state["last"][name] = cid

    def export(self):
        kept = self.changes
        changes = {cid: dict(c, causes=[x for x in c["causes"] if x in kept],
                             older=any(x not in kept for x in c["causes"]))
                   for cid, c in kept.items()}
        steps = [{"line": s["line"], "frame": s["frame"], "stack": s["stack"],
                  "changes": [c for c in s["changes"] if c in kept]}
                 for s in self.steps]
        used = {c["frame"] for c in changes.values()}
        used.update(f for s in steps for f in s["stack"])
        return {"steps": steps, "changes": changes, "base": list(self.base.values()),
                "funcs": {f: self.funcs[f] for f in used}, "dropped": self.dropped}


def trace_file(path, max_steps=5000, args=()):
    path = os.path.abspath(path)
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    tracer = Tracer(path, source, max_steps)
    code = compile(source, path, "exec")
    error = None
    old_path, old_argv = sys.path[:], sys.argv[:]
    sys.path.insert(0, os.path.dirname(path))
    sys.argv = [path, *args]
    try:
        sys.settrace(tracer.trace)
        exec(code, {"__name__": "__main__", "__file__": path})
    except SystemExit as exc:
        if exc.code not in (None, 0):
            error = f"SystemExit: {exc.code}"
    except KeyboardInterrupt:
        error = "stopped with Ctrl+C"
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        sys.settrace(None)
        sys.path[:], sys.argv[:] = old_path, old_argv
    return {"file": os.path.basename(path), "source": source.splitlines(),
            "error": error, **tracer.export()}
