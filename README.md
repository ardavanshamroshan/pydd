<div align="center">
  <img src="https://raw.githubusercontent.com/ardavanshamroshan/pydd/main/.github/readme/banner.png" alt="pydd web debugger" width="100%">
</div>

# pydd

Inspect Python objects in the browser while developing FastAPI, Flask or Django applications. Outside an HTTP request, pydd uses [pydump](https://pypi.org/project/pydump-dd/) to display values in the terminal.

[English documentation](https://ardavanshamroshan.github.io/pydd/) · [فارسی](https://ardavanshamroshan.github.io/pydd/fa/) · [PyPI](https://pypi.org/project/pydd-web/) · [GitHub releases](https://github.com/ardavanshamroshan/pydd/releases)

## Install 0.2.7 from GitHub Releases

```bash
python -m pip install https://github.com/ardavanshamroshan/pydump/releases/download/v0.2.7/pydump_dd-0.2.7-py3-none-any.whl https://github.com/ardavanshamroshan/pydd/releases/download/v0.2.7/pydd_web-0.2.7-py3-none-any.whl
```

## Try it in a local FastAPI app

In a Python 3.10+ virtual environment, install the web package and server.

```bash
python -m pip install "pydd-web[fastapi]" uvicorn
```

Save the following as `main.py`. Import pydd before creating the FastAPI application.

```python
from fastapi import FastAPI
from pydd import dd

app = FastAPI()

@app.get("/orders/{order_id}")
def show_order(order_id: int):
    order = {"id": order_id, "items": [{"sku": "A", "qty": 2}]}
    dd(order)
    return order
```

Run `python -m uvicorn main:app --reload` and open [order 17](http://127.0.0.1:8000/orders/17). Expand `items` to see the quantity. An HTTP 500 with the dump is expected. Remove `dd(order)` and refresh to see the ordinary JSON response.

Use synthetic data on a local development server. Remove dump calls before deploying.

## Preview

<p align="center">
  <img src="docs/assets/images/pydd-dd-web-result.jpg" width="820" alt="pydd HTML dump in the browser" />
</p>

### In a web request (HTML)

Visiting a debug route returns a **500** response with an interactive dark-theme dump:

<p align="center">
  <img src="docs/assets/images/pydd-dd-dict-panel.jpg" width="720" alt="Browser dict dump" />
</p>

<p align="center">
  <img src="docs/assets/images/pydd-dd-web-result.jpg" width="720" alt="Multiple variable dumps" />
</p>

Click nested headers to expand data in the browser.

### Outside a request (terminal)

Same data falls back to **pydump** text on stderr — fully expanded, no collapse:

<p align="center">
  <img src="docs/assets/images/pydump-dd-terminal-result.jpg" width="720" alt="Terminal dump via pydump" />
</p>

### Boot-time dump (`dd(app)`)

Pass your FastAPI app at import time to arm a dump while the server keeps running. Refresh the existing tab (or visit the printed URL) to see it — no auto-open:

```python
app = FastAPI()
dd(app)  # every request serves dump HTML until restart
```

## Introduction

`pydd` wires `pydump` into popular Python web frameworks:

| Framework | Setup |
|-----------|--------|
| **FastAPI** | Import `pydd` before creating the app, or call `install_fastapi(app)` before serving requests |
| **Flask** | `install_flask(app)` |
| **Django** | `PyddMiddleware` in `MIDDLEWARE` |

In a wired view, use `from pydd import dd`. The terminal helper `pydump.dd()` can stop the process. Inside an HTTP request, `pydd.dd()` raises `DdException` with HTML; the framework returns it as a 500 page. Outside a request, behavior matches `pydump`.

## Installation

PyPI distribution names: **`pydd-web`** (this package) and **`pydump-dd`** (terminal core, dependency).  
Import names unchanged: `import pydd`, `import pydump`.

Install **pydd only** (pulls in pydump-dd):

```bash
pip install pydd-web
# or with a framework extra
pip install "pydd-web[fastapi]"
pip install "pydd-web[flask]"
pip install "pydd-web[django]"
pip install "pydd-web[all]"
```

Install **pydump only** (terminal, no web — no pydd):

```bash
pip install pydump-dd
```

### pip + venv

```bash
cd myapp
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install pydd-web
```

With a framework extra (when you do not already have it installed):

```bash
pip install "pydd-web[fastapi]"
pip install "pydd-web[flask]"
pip install "pydd-web[django]"
pip install "pydd-web[all]"
```

| Extra | Adds |
|-------|------|
| `fastapi` | FastAPI |
| `flask` | Flask |
| `django` | Django |
| `all` | All three |

### uv

```bash
cd myapp
uv add pydd-web
# or
uv add "pydd-web[fastapi]"
```

`pyproject.toml`:

```toml
[project]
dependencies = [
    "fastapi[standard]",
    "pydd-web>=0.2.2",
]
```

Run:

```bash
uv run uvicorn main:app --reload
```

`pydump-dd` is pulled in automatically as a dependency of `pydd-web`.

### Install into the pydd repo itself (development)

With the [pydump repository](https://github.com/ardavanshamroshan/pydump) checked out beside `pydd`, run these commands from the `pydd` directory.

```bash
uv venv
uv pip install -e ../pydump -e ".[dev]"
.venv/bin/python -m pytest -q
```

## FastAPI

### Install and run

```bash
cd myapp
uv init                    # skip if project exists
uv add "fastapi[standard]"
uv add pydd-web
uv run uvicorn main:app --reload
```

Or with pip:

```bash
pip install "pydd-web[fastapi]" uvicorn
uvicorn main:app --reload
```

`pyproject.toml` (uv):

```toml
dependencies = ["fastapi[standard]", "pydd-web>=0.2.2"]
```

### Code

```python
from pathlib import Path
from fastapi import FastAPI
from pydd import configure, dd

configure(project_root=Path(__file__).resolve().parent)

app = FastAPI()

@app.get("/posts/{post_id}")
def show_post(post_id: int):
    post = {"id": post_id, "title": "Sample post"}
    dd(post)   # HTML 500 in browser
```

Importing `pydd` patches `FastAPI.__init__` to register middleware and a `DdException` handler. No manual `install()` call.

### Boot dump

```python
app = FastAPI()
dd(app)   # arms HTML on app; refresh http://127.0.0.1:8000/
```

Useful when debugging app wiring at startup. **Every request** returns the dump until you remove `dd(app)` and restart. No browser is opened automatically.

### Verify

```bash
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/posts/1
# 500 when dd() runs in route
```

---

## Flask

### Install and run

```bash
cd myapp
uv init
uv add flask
uv add pydd-web
uv run python app.py
```

Or with pip:

```bash
pip install "pydd-web[flask]"
python app.py
```

### Code

```python
from pathlib import Path
from flask import Flask, request
from pydd import configure, dd
from pydd.integrations import install_flask

configure(project_root=Path(__file__).resolve().parent)

app = Flask(__name__)
install_flask(app)

@app.get("/dd")
def debug_dump():
    dd({
        "title": "Flask dd test",
        "query": dict(request.args),
    })
```

For async Flask views, install `flask[async]` as well.

`install_flask` registers `before_request` / `teardown_request` for the request flag and an error handler for `DdException`.

---

## Django

### Install and run

```bash
cd myapp
uv init
uv add django
uv add pydd-web
uv run python manage.py migrate
uv run python manage.py runserver
```

Or with pip:

```bash
pip install "pydd-web[django]"
python manage.py migrate
python manage.py runserver
```

### Settings

```python
# config/settings.py
from pathlib import Path
from pydd import configure

BASE_DIR = Path(__file__).resolve().parent.parent
configure(project_root=BASE_DIR)

MIDDLEWARE = [
    # ...
    "pydd.integrations.django.PyddMiddleware",
]
```

### View

```python
# debugapp/views.py
from django.http import HttpResponse
from pydd import dd

def home(request):
    return HttpResponse('<a href="/dd/">/dd/</a>')

def debug_dump(request):
    dd({
        "title": "Django dd test",
        "query": dict(request.GET),
    })
```

`PyddMiddleware` sets the request context and handles `DdException` from views in `process_exception`, returning an HTML response with status 500.

---

## Debugging pytest tests

Call `dd()` in a test or fixture and run `python -m pytest` as usual.
Pytest shows the values and source location, then stops the session with exit code 1.
`pydump-dd` 0.2.7 includes a pytest plugin that
prints each value once after the summary. Named values retain their labels
and the first value shows the call site. With plugin autoload disabled, pytest
shows the dump in its ordinary exit message instead.

```python
from pydd import dd

def test_profile():
    profile = {"name": "Alice"}
    dd(profile)
```

Use `dump()` to continue running tests. Normal pytest output capture applies to `dump()`.

## Usage reference

### API

| Call | In HTTP request | CLI / script | `dd(app)` boot |
|------|-----------------|----------------|----------------|
| `dd(x)` | HTML 500 | stderr + exit 1 | arm HTML (refresh tab) |
| `dump(x)` | stderr only | stderr only | stderr only |
| `render_html(x)` | string | string | string |
| `render_text(x)` | string | string | string |
| `install_helpers()` | inject builtins (auto on `import pydd`; overrides pydump) | | |

After `import pydd` once (e.g. in `main.py`), use `dd` / `dump` in any module without importing them again.

### Editor / linter (Ruff, Pyright, PyCharm)

Runtime inject ≠ static name. Ruff / basedpyright / Pylance / PyCharm do **not** see `builtins.dd` from `install_helpers()`. Runtime works; the editor stays blind unless you configure or import.

**Ruff** — treat helpers like real builtins in the consumer `pyproject.toml`:

```toml
[tool.ruff]
builtins = ["dd", "dump"]
```

**Cursor / VS Code / basedpyright / Pylance** — prefer an explicit import (cleanest for the IDE):

```python
from pydd import dd, dump

dd(user)
```

Same functions as the builtins path. Still fine to keep `import pydd` in `main.py` for FastAPI patch + runtime inject.

Type-only alternative (bare `dd()` at runtime, import for the checker only):

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pydd import dd, dump

dd(user)
```

**PyCharm** — Inspections → Python → Unresolved references → ignored identifiers: `dd`, `dump` — or use `from pydd import dd`.

Do **not** ship a full `typings/builtins.pyi` to fake these names: a complete `builtins.pyi` can replace typeshed stubs and break typing for the whole project.

### Multiple values

```python
dd(user, post, filters=query_params)
```

### Configure tips

```python
from pathlib import Path
from pydd import configure

configure(project_root=Path(__file__).resolve().parent)
```

## Advantages

- **Two modes, one API** — HTML in requests, text elsewhere
- **FastAPI zero-config** — import and use
- **Laravel-style helpers** — `import pydd` once, then `dd` / `dump` as builtins
- **Includes pydump** — terminal debugging without a second dependency
- **Interactive HTML** — expand/collapse nested structures in the browser
- **Boot mode** — inspect a FastAPI app at startup without killing the server
- **Framework hooks** — Flask and Django supported explicitly
- **Shared inspection** — same `DumpNode` tree as `pydump`

## Disadvantages

- **Not for production** — `dd()` is a debugger; it stops the request with HTTP 500
- **Boot mode hijacks all routes** — while armed, every URL serves the dump
- **HTML collapse does not exist in terminal** — use `render_text` / `pydump` for full CLI trees
- **Dynamic builtins vs checkers** — Ruff needs `builtins = ["dd", "dump"]`; Pyright/Pylance need an explicit or `TYPE_CHECKING` import (see Editor / linter)
- Importing `pydd`, including `pydd.integrations`, patches `FastAPI.__init__` when FastAPI is installed. Use `pydump` alone for terminal output without this patch.
- **Limited object dumping** — same introspection limits as `pydump`
- **Django** — requires middleware entry in `settings.py` (not automatic)

## pydump vs pydd

| Need | Package |
|------|---------|
| Scripts, CLI, tests, notebooks | `pydump` |
| FastAPI / Flask / Django | `pydd` |
| Both | `pydd` only |

## License

MIT
