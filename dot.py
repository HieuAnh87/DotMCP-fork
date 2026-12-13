"""Run with uv run dot.py, or use the stdio subcommand from a local MCP client."""
import asyncio
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import urlsplit

import httpx

DATA = Path(__file__).resolve().parent / ".data"
LOCAL = "http://127.0.0.1:18787/mcp/orchestrator"


def stdio():
    key = (DATA / "client").read_text().strip()
    with httpx.Client(trust_env=False, timeout=120, headers={"Authorization": "Bearer " + key}) as client:
        for line in sys.stdin.buffer:
            msg = json.loads(line)
            try:
                reply = client.post(LOCAL, json=msg)
                reply.raise_for_status()
                if reply.content:
                    print(reply.text, flush=True)
            except httpx.HTTPError:
                if "id" in msg:
                    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"],
                                      "error": {"code": -32603, "message": "Check DotMCP local service"}}), flush=True)


def funnel_origin():
    path = DATA / "funnel"
    if path.exists():
        value = path.read_text().strip()
    else:
        print("在另一终端执行 tailscale funnel --bg 18788，按提示启用公网访问。")
        value = input("粘贴 Funnel HTTPS 地址（例如 https://device.example.ts.net）：").strip()
    if not re.fullmatch(r"https://[a-z0-9-]+(?:[.][a-z0-9-]+)+[.]ts[.]net/?", value, re.I):
        raise SystemExit("需要 Funnel 输出的 https://设备名.网络名.ts.net 根地址，不含 /mcp")
    origin = value.rstrip("/").lower()
    path.write_text(origin)
    return origin


async def open_ngrok():
    try:
        import ngrok
    except ImportError:
        raise SystemExit("请运行 uv run --extra ngrok dot.py ngrok") from None
    token = DATA / "ngrok"
    if not token.exists():
        value = getpass.getpass("ngrok authtoken (https://dashboard.ngrok.com/get-started/your-authtoken): ").strip()
        if not value:
            raise SystemExit("Missing ngrok authtoken")
        token.write_text(value)
    return await ngrok.forward("127.0.0.1:18788", authtoken=token.read_text().strip())


async def serve(mode="tailscale"):
    import uvicorn
    DATA.mkdir(mode=0o700, exist_ok=True)
    key = DATA / "client"
    if not key.exists():
        key.write_text(secrets.token_urlsafe(32))
    listener = None
    import socket
    sockets = []
    try:
        for port in (18787, 18788):
            sock = socket.socket()
            sockets.append(sock)
            sock.bind(("127.0.0.1", port))
        if mode == "ngrok":
            listener = await open_ngrok()
            origin = listener.url()
        else:
            origin = funnel_origin()
        password = secrets.token_urlsafe(12)
        os.environ.update(PUBLIC_DOMAIN=urlsplit(origin).netloc, APPROVAL_PASSWORD=password,
                          AG_API_KEY=key.read_text().strip(), DOT_MCP_DB_PATH=str(DATA / "tasks.sqlite3"))
        import server

        async def router(scope, receive, send):
            if scope["type"] == "http":
                local = scope["server"][1] == 18787
                path = scope["path"].rstrip("/")
                private = path in ("", "/health", server.ORCHESTRATOR_PATH, "/chat") or path.startswith(("/api/", "/chat/"))
                if path != "/favicon.ico" and local != private:
                    return await server.Response(status_code=404)(scope, receive, send)
            await server.app(scope, receive, send)

        print("本地面板: http://127.0.0.1:18787/chat\nDot MCP:", origin + "/mcp", "\n授权密码:", password, "\n本地主控:", LOCAL,
              "\nstdio: uv run --directory \"" + str(DATA.parent) + "\" dot.py stdio", flush=True)
        config = uvicorn.Config(router, proxy_headers=False, access_log=False, ws="none")
        await uvicorn.Server(config).serve(sockets=sockets)
    finally:
        for sock in sockets:
            sock.close()
        if listener is not None:
            await listener.close()


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["stdio"]:
        stdio()
    elif sys.argv[1:] in ([], ["ngrok"]):
        asyncio.run(serve(*sys.argv[1:]))
    else:
        raise SystemExit("uv run dot.py [stdio|ngrok]")
