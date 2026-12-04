"""Bounded child-process entry point for local student policies."""
import contextlib
import io
import json
import sys
from simulation.engine import _run


if __name__ == "__main__":
    try:
        arguments = json.load(sys.stdin)
        with contextlib.redirect_stdout(io.StringIO()):
            result = _run(**arguments)
        response = {"result": result}
    except Exception as error:
        response = {"error": f"{type(error).__name__}. {error}"}
    print(json.dumps(response, allow_nan=False))
