"""Adaptador local para testes do contrato HTTP sem abrir uma porta."""
import asyncio
import sys
from urllib.parse import urlsplit
from backend.main import app


async def get(url):
    async def tick():
        while True:
            await asyncio.sleep(0.005)
    timer = asyncio.create_task(tick())
    messages = []
    uri = urlsplit(url)

    async def receive():
        return {'type':'http.request','body':b''}

    async def send(message):
        messages.append(message)

    await app({'type':'http','method':'GET','path':uri.path,
               'query_string':uri.query.encode(),'headers':[],
               'scheme':'http','http_version':'1.1','server':('localhost',8000)},
              receive,send)
    timer.cancel()
    return messages[0]['status'],b''.join(m.get('body',b'') for m in messages)


if __name__=='__main__':
    status,body=asyncio.run(get(sys.argv[1]))
    if status!=200:
        raise RuntimeError((status,body))
    sys.stdout.buffer.write(body)
