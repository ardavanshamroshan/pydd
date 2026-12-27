"""Exercise pydd through real HTTP dispatch without opening network sockets."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from pydd.context import in_request
from pydd.integrations import install_fastapi, install_flask

import pydump
from pydd import dd, dump


def _probe(mode):
    assert in_request()
    if mode == 'error':
        raise ValueError('ordinary failure')
    if mode == 'debug':
        payload = {'name': 'نیما & Ada', 'roles': ['editor']}
        dd(payload, count=2)
        raise AssertionError('dd returned')
    dump('continue in handler')
    pydump.dump('terminal only')
    return 'normal response'


def _check_routes(get, capsys):
    assert not in_request()
    for path in ('/debug', '/normal', '/error', '/normal'):
        if path == '/error':
            with pytest.raises(ValueError, match='ordinary failure'):
                get(path)
        else:
            status, media, body = get(path)
            if path == '/debug':
                assert status == 500
                assert media.startswith('text/html')
                assert 'sf-dump-toggle' in body
                assert 'نیما &amp; Ada' in body and 'editor' in body
                assert '· payload · dict' in body and '· count · scalar' in body
                assert '$payload' not in body and '$count' not in body
                assert 'test_frameworks.py:' in body
            else:
                assert status == 200 and body == 'normal response'
                err = capsys.readouterr().err
                assert 'continue in handler' in err and 'terminal only' in err
        assert not in_request()


def test_fastapi_sync_and_async(capsys):
    from fastapi import FastAPI
    from fastapi.responses import PlainTextResponse
    from fastapi.testclient import TestClient

    app = FastAPI()
    assert app._pydd_installed
    middleware = list(app.user_middleware)
    install_fastapi(app)
    assert app.user_middleware == middleware

    @app.get('/sync/{mode}')
    def sync_view(mode: str):
        return PlainTextResponse(_probe(mode))

    @app.get('/async/{mode}')
    async def async_view(mode: str):
        await asyncio.sleep(0)
        return PlainTextResponse(_probe(mode))

    with TestClient(app) as client:
        def get(path):
            response = client.get(path)
            return response.status_code, response.headers['content-type'], response.text

        _check_routes(lambda path: get('/sync' + path), capsys)
        _check_routes(lambda path: get('/async' + path), capsys)


def test_fastapi_websocket_stays_outside_http_scope():
    from fastapi import FastAPI, WebSocket
    from fastapi.testclient import TestClient

    app = FastAPI()

    @app.websocket('/socket')
    async def socket(ws: WebSocket):
        await ws.accept()
        await ws.send_json({'http': in_request()})
        await ws.close()

    with TestClient(app) as client, client.websocket_connect('/socket') as ws:
        assert ws.receive_json() == {'http': False}


def test_flask(capsys):
    from flask import Flask

    app = Flask(__name__)
    app.testing = True
    install_flask(app)
    install_flask(app)

    @app.get('/sync/<mode>')
    def view(mode):
        return _probe(mode)

    @app.get('/async/<mode>')
    async def async_view(mode):
        await asyncio.sleep(0)
        return _probe(mode)

    with app.test_client() as client:
        def get(path):
            response = client.get(path)
            return response.status_code, response.content_type, response.get_data(as_text=True)

        _check_routes(lambda path: get('/sync' + path), capsys)
        _check_routes(lambda path: get('/async' + path), capsys)


def test_flask_overlapping_requests():
    from flask import Flask

    app = Flask(__name__)
    app.testing = True
    install_flask(app)
    first_started, second_started, first_done = Event(), Event(), Event()

    @app.get('/first')
    def first():
        first_started.set()
        assert second_started.wait(5)
        dd('first request')

    @app.get('/second')
    def second():
        second_started.set()
        assert first_done.wait(5)
        dd('second request')

    def request(path):
        try:
            response = app.test_client().get(path)
            assert response.status_code == 500
            assert path[1:] + ' request' in response.get_data(as_text=True)
            assert not in_request()
        finally:
            if path == '/first':
                first_done.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(request, '/first')
        assert first_started.wait(5)
        b = pool.submit(request, '/second')
        a.result()
        b.result()


def test_django_sync_and_async(capsys):
    import django
    from django.conf import settings
    from django.http import HttpResponse
    from django.test import AsyncClient, Client, override_settings
    from django.urls import path

    if not settings.configured:
        settings.configure(SECRET_KEY='test-only', INSTALLED_APPS=[])
        django.setup()

    def sync_view(request, mode):
        return HttpResponse(_probe(mode))

    async def async_view(request, mode):
        await asyncio.sleep(0)
        return HttpResponse(_probe(mode))

    routes = (path('sync/<mode>', sync_view), path('async/<mode>', async_view))
    with override_settings(
        ROOT_URLCONF=routes,
        MIDDLEWARE=['pydd.integrations.django.PyddMiddleware'],
    ):
        client = Client()
        async_client = AsyncClient()

        def get(path):
            response = client.get('/sync' + path)
            return response.status_code, response['Content-Type'], response.content.decode()

        async def async_get(path):
            response = await async_client.get('/async' + path)
            return response.status_code, response['Content-Type'], response.content.decode()

        _check_routes(get, capsys)
        _check_routes(lambda path: asyncio.run(async_get(path)), capsys)


def test_detached_fastapi_task_cannot_reuse_completed_request():
    import httpx
    from fastapi import FastAPI

    async def exercise():
        app = FastAPI()
        finished = asyncio.Event()
        tasks = []

        async def detached():
            await finished.wait()
            assert not in_request()
            # Catch even SystemExit here so a regression cannot exit the runner.
            with pytest.raises(BaseException) as raised:
                dd('late dump')
            assert isinstance(raised.value, RuntimeError)
            assert 'request ended' in str(raised.value)

        @app.get('/')
        async def view():
            tasks.append(asyncio.create_task(detached()))
            return {'active': in_request()}

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url='http://test') as client:
            response = await client.get('/')
            assert response.json() == {'active': True}
        finished.set()
        await tasks[0]
        assert not in_request()

    asyncio.run(exercise())
