"""Run the JS DOM against FastAPI via stdin/stdout without TCP."""
import asyncio
import subprocess
from .asgi import get


async def run():
    with subprocess.Popen(['node','tests/ui.cjs'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as node:
        for line in node.stdout:
            code, body = await get(line.strip())
            if code != 200:
                raise RuntimeError(body[:200])
            print(body.decode().replace('\n',''),file=node.stdin,flush=True)
        return node.wait()


raise SystemExit(asyncio.run(run()))
