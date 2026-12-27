"""FastAPI integration."""

from __future__ import annotations

from typing import Any

from pydd.context import DdException, reset_in_request, set_in_request

_PATCHED = False


class _RequestScope:
    """Run HTTP handlers in the caller's task and preserve application exceptions."""

    def __init__(self, app: Any, owner: Any) -> None:
        self.app = app
        self.owner = owner

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return

        boot = getattr(self.owner, '_pydd_boot_html', None)
        if boot is not None:
            from fastapi.responses import HTMLResponse
            await HTMLResponse(content=boot, status_code=500)(scope, receive, send)
            return

        token = set_in_request(True)
        try:
            await self.app(scope, receive, send)
        finally:
            reset_in_request(token)


def install_fastapi(app: Any) -> None:
    if getattr(app, '_pydd_installed', False):
        return

    app.add_middleware(_RequestScope, owner=app)

    @app.exception_handler(DdException)
    async def _on_dd(request: Any, exc: DdException) -> Any:
        from fastapi.responses import HTMLResponse
        return HTMLResponse(content=exc.html, status_code=500)

    app._pydd_installed = True


def patch_fastapi() -> None:
    global _PATCHED
    if _PATCHED:
        return
    try:
        from fastapi import FastAPI
    except ImportError:
        return
    original = FastAPI.__init__

    def wrapped(self: Any, *args: Any, **kwargs: Any) -> None:
        original(self, *args, **kwargs)
        install_fastapi(self)

    FastAPI.__init__ = wrapped  # type: ignore[method-assign]
    _PATCHED = True
