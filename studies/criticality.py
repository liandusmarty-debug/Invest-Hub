"""Compatibility shim: the kit's gauges now live in the investhub package."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from investhub.gauges import *  # noqa: E402,F401,F403
from investhub.lppls import *  # noqa: E402,F401,F403
from investhub.lppls import _fits_for_end, _fit_window, _sse_given, _solve4  # noqa: E402,F401
from investhub.tails import *  # noqa: E402,F401,F403
