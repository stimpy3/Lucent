"""Lets LangGraph import on a laptop where Smart App Control blocks `meteorjson`'s DLL (13 Dec 2026).

LangGraph's client and tracing libraries import meteorjson (a new fork of orjson). We use neither: the
call graph runs in memory. So when the real module cannot load, a stand-in on Python's own json takes its
place. Nothing about the Windows protection is changed, and the blocked file is never run. Like
pipeline.stub_librosa.
"""
import json
import sys
import types


def stub_meteorjson():
    try:
        import meteorjson  # noqa: F401
        return
    except ImportError:
        pass

    def dumps(value, default=None, option=0):
        return json.dumps(value, default=default, ensure_ascii=False, separators=(",", ":")).encode()

    stub = types.ModuleType("meteorjson")
    stub.dumps, stub.loads = dumps, json.loads
    stub.JSONDecodeError, stub.JSONEncodeError = json.JSONDecodeError, TypeError
    stub.Fragment = type("Fragment", (), {"__init__": lambda self, data: setattr(self, "data", data)})
    stub.__getattr__ = lambda name: 0 if name.startswith("OPT_") else (_ for _ in ()).throw(AttributeError(name))
    sys.modules["meteorjson"] = stub
