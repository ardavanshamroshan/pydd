"""Smoke tests for pydd."""

import subprocess
import sys

import pytest

from pydd import DdException, configure, dd, dump, render_html, render_text


def test_render_html_dict():
    html = render_html({'tags': ['python', 'debug']})
    assert 'dict:1' in html
    assert 'list:2' in html
    assert 'sf-dump-toggle' in html


def test_render_html_multiple_dumps_separated():
    html = render_html({'a': 1}, {'b': 2})
    assert html.count('<pre class=sf-dump>') == 2
    assert 'margin:0 0 1em' in html


def test_render_html_tip_after_arrow():
    html = render_html({'a': 1})
    assert 'sf-dump-arrow' in html
    assert 'sf-dump-tip-in' in html
    assert 'sf-dump-tip-out' in html
    # Expanded: tip-in after arrow, before <samp>
    arrow_idx = html.find('sf-dump-arrow')
    tip_in_idx = html.find('sf-dump-tip-in', arrow_idx)
    samp_idx = html.find('<samp', arrow_idx)
    assert tip_in_idx != -1 and samp_idx != -1
    assert tip_in_idx < samp_idx
    # Collapsed: tip-out after closing ]
    close_idx = html.find('</samp>]')
    tip_out_idx = html.find('sf-dump-tip-out', close_idx)
    assert tip_out_idx != -1


def test_render_text_via_pydump():
    text = render_text({'a': 1}, color=False)
    assert 'dict:1' in text


def test_dump_stderr(capsys):
    dump('hello')
    assert 'hello' in capsys.readouterr().err


def test_dd_exception_payload():
    exc = DdException('<html>x</html>')
    assert exc.html == '<html>x</html>'


def test_configure():
    configure(project_root='.')


def test_dd_boot_mode_no_exit():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    dd(app)
    assert getattr(app, '_pydd_boot_html', None)
    client = TestClient(app, raise_server_exceptions=False)
    r = client.get('/')
    assert r.status_code == 500
    assert 'sf-dump' in r.text


def test_dd_var_outside_request_does_not_arm(monkeypatch, capsys):
    """FastAPI existing must not hijack dd(var) into boot mode."""
    from fastapi import FastAPI

    app = FastAPI()
    monkeypatch.delenv('PYTEST_CURRENT_TEST')
    with pytest.raises(SystemExit) as exc:
        dd({'x': 1})
    assert exc.value.code == 1
    assert 'test_pydd.py:' in capsys.readouterr().err
    assert getattr(app, '_pydd_boot_html', None) is None


def test_builtins_helpers_override_pydump():
    import builtins

    assert builtins.dd is dd
    assert builtins.dump is dump
    dump('via-builtin')
    with pytest.raises(pytest.exit.Exception) as exc:
        builtins.dd({'x': 1})
    assert exc.value.returncode == 1


def test_request_dd_still_returns_html_during_pytest():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()

    @app.get('/')
    async def index():
        dd('request dump')

    with TestClient(app) as client:
        response = client.get('/')
    assert response.status_code == 500
    assert response.headers['content-type'].startswith('text/html')
    assert 'request dump' in response.text


def test_fixture_dd_stops_pytest_with_default_capture(tmp_path):
    test = tmp_path / 'test_profile.py'
    test.write_text('''import pytest
from pydd import dd

@pytest.fixture
def service():
    profile = {'name': 'Alice'}
    dd(profile)

def test_first(service):
    pass

def test_second(service):
    pass
''')
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', test.name], cwd=tmp_path,
        capture_output=True, text=True, check=False, timeout=30,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert output.count('Alice') == 1, output
    assert output.count('test_profile.py:7') == 1
    assert output.count('profile = dict:') == 1
    assert '$profile' not in output
    assert '1 dump' in output
    assert '_pytest.outcomes.Exit' not in output
    assert 'SystemExit' not in output and 'AssertionError' not in output


def test_html_preserves_dollars_in_values_only():
    price = '$10'
    html = render_html(price)
    assert 'price · scalar · str' in html
    assert '$10' in html and '$price' not in html


def test_html_dump_of_mock_is_read_only():
    from unittest.mock import AsyncMock, MagicMock

    users = AsyncMock()
    users.add = AsyncMock()
    mapping = MagicMock(spec=dict)
    html = render_html(users, mapping)
    assert 'add' in html and 'awaits=0' in html
    assert users.mock_calls == [] and mapping.mock_calls == []
