"""Adaptador local para testes do contrato HTTP sem abrir uma porta."""
import asyncio
import json
import sys
from urllib.parse import urlsplit
from backend.main import app


async def request(method, url, payload=None, headers=None):
    async def tick():
        while True:
            await asyncio.sleep(0.005)
    timer = asyncio.create_task(tick())
    messages = []
    uri = urlsplit(url)
    body = b'' if payload is None else json.dumps(payload).encode('utf-8')
    header_list = [(key.lower().encode(), value.encode())
                   for key, value in (headers or {}).items()]
    if payload is not None:
        header_list.append((b'content-type', b'application/json'))
    sent = False

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {'type': 'http.request', 'body': body, 'more_body': False}
        return {'type': 'http.disconnect'}

    async def send(message):
        messages.append(message)

    await app({'type': 'http', 'method': method, 'path': uri.path,
               'query_string': uri.query.encode(), 'headers': header_list,
               'scheme': 'http', 'http_version': '1.1', 'server': ('localhost', 8000)},
              receive, send)
    timer.cancel()
    status = messages[0]['status']
    response_body = b''.join(m.get('body', b'') for m in messages)
    response_headers = {k.decode().lower(): v.decode()
                        for k, v in messages[0].get('headers', [])}
    return status, response_body, response_headers


async def get(url):
    status, body, _ = await request('GET', url)
    return status, body


async def post(url, payload, headers=None):
    return await request('POST', url, payload, headers)


if __name__ == '__main__':
    status, body = asyncio.run(get(sys.argv[1]))
    if status != 200:
        raise RuntimeError((status, body))
    sys.stdout.buffer.write(body)
