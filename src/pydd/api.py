"""pydd public API — HTML dd for web frameworks, terminal via pydump."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from pydump import configure as pydump_configure
from pydump import dd as pydump_dd
from pydump import render_text as pydump_render_text
from pydump.helpers import install_helpers as _install_helpers

from pydd.boot import arm, find_app
from pydd.context import DdException, in_request, request_finished
from pydd.html import build_html

__all__ = [
    'dd',
    'dump',
    'configure',
    'render_html',
    'render_text',
    'install_helpers',
    'DdException',
]

_PACKAGE = Path(__file__).resolve().parent
_SKIP = (str(_PACKAGE),)


def configure(*, project_root: Path | str | None = None) -> None:
    pydump_configure(project_root=project_root)


def render_html(*args: Any, **kwargs: Any) -> str:
    return build_html(*args, **kwargs)


def render_text(*args: Any, **kwargs: Any) -> str:
    return pydump_render_text(*args, skip_packages=_SKIP, **kwargs)


def dump(*args: Any, **kwargs: Any) -> None:
    """Always terminal stderr (same as pydump.dump), tip skips pydd."""
    print(render_text(*args, **kwargs), file=sys.stderr)


def dd(*args: Any, **kwargs: Any) -> None:
    """Dump and die.

    - Inside wired HTTP request → raise DdException(HTML)
    - After a detached task outlives the request → raise RuntimeError
    - With FastAPI app arg → arm dump (server stays up; refresh tab)
    - Else → pydump stops the pytest session or CLI process
    """
    if in_request():
        raise DdException(build_html(*args, **kwargs))
    if request_finished():
        # A detached task cannot send HTML or safely exit the server process.
        raise RuntimeError('dd() called after the request ended. Use dump() in background tasks.')
    app = find_app(*args, **kwargs)
    if app is not None:
        arm(app, build_html(*args, **kwargs))
        return
    pydump_dd(*args, skip_packages=_SKIP, **kwargs)


def install_helpers() -> None:
    """Expose web-aware ``dd`` / ``dump`` as builtins (overrides pydump)."""
    _install_helpers(dd=dd, dump=dump)
