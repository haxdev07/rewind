"""Short, cheap text for a variable's value."""
import reprlib
import zlib

_short = reprlib.Repr()
_short.maxstring = _short.maxother = 120
_short.maxlist = _short.maxtuple = _short.maxset = 8
_short.maxdict = 6


def show(value):
    try:
        shape = getattr(value, "shape", None)
        if isinstance(shape, tuple) and shape and hasattr(value, "dtype"):
            return _array(value, shape)
        if isinstance(value, (list, tuple, dict, set)) and len(value) > 8:
            return f"{type(value).__name__}(len={len(value)}) {_short.repr(value)}"
        return _short.repr(value)
    except Exception:
        return f"<{type(value).__name__}>"


def _array(value, shape):
    text = f"{type(value).__name__} {shape} {value.dtype}"
    try:
        # A tag from 64 sampled items, so most changes are noticed cheaply.
        sample = value.flat[::max(1, value.size // 64)].tobytes()
        text += f" #{zlib.crc32(sample) & 0xffff:04x}"
    except Exception:
        pass
    return text
