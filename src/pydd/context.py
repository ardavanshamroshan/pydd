"""Request-scope flag so dd() knows HTTP vs CLI."""

from __future__ import annotations

from contextvars import ContextVar


class _RequestState:
    # Child tasks copy the context but share this one request's lifetime.
    def __init__(self) -> None:
        self.active = True


_IN_REQUEST: ContextVar[_RequestState | None] = ContextVar('pydd_http', default=None)


class DdException(Exception):
    """Raised inside HTTP request; framework returns HTML 500."""

    def __init__(self, content: str) -> None:
        self.html = content
        super().__init__('dd')


def in_request() -> bool:
    state = _IN_REQUEST.get()
    return state is not None and state.active


def request_finished() -> bool:
    state = _IN_REQUEST.get()
    return state is not None and not state.active


def set_in_request(value: bool):
    return _IN_REQUEST.set(_RequestState() if value else None)


def reset_in_request(token) -> None:
    state = _IN_REQUEST.get()
    _IN_REQUEST.reset(token)
    if state is not None:
        state.active = False
