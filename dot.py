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
    if not re.fullmatch(r"https://[a-z0-9-]+(?:[.][a-z0-9-]+)+/?", value, re.I):
        raise SystemExit("需要 https:// 隧道根地址（任意域名，Cloudflare OK），不含 /mcp")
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
            sock.bind((os.environ.get("DOT_MCP_BIND", "127.0.0.1").strip() or "127.0.0.1", port))
        if mode == "ngrok":
            listener = await open_ngrok()
            origin = listener.url()
        else:
            origin = funnel_origin()
        pw_path = DATA / "password"
        password = (os.environ.get("APPROVAL_PASSWORD") or "").strip()
        if not password and pw_path.exists():
            password = pw_path.read_text().strip()
        if not password:
            password = secrets.token_urlsafe(12)
            pw_path.write_text(password)
        secret_path = DATA / "session_secret"
        if not secret_path.exists():
            secret_path.write_text(secrets.token_urlsafe(32))
        os.environ.update(PUBLIC_DOMAIN=urlsplit(origin).netloc, APPROVAL_PASSWORD=password,
                          SESSION_SECRET=secret_path.read_text().strip(),
                          AG_API_KEY=key.read_text().strip(), DOT_MCP_DB_PATH=str(DATA / "tasks.sqlite3"))
        import server

        async def router(scope, receive, send):
            if scope["type"] == "http":
                local = scope["server"][1] == 18787
                path = scope["path"].rstrip("/")
                private = path in ("", "/health", server.ORCHESTRATOR_PATH) or path.startswith("/api/")
                shared = (
                    path == "/chat" or path.startswith("/chat/") or path == "/favicon.ico"
                    or path == server.ORCHESTRATOR_PATH
                )
                if not shared and local != private:
                    return await server.Response(status_code=404)(scope, receive, send)
            await server.app(scope, receive, send)

        print("本地面板: http://127.0.0.1:18787/chat\n公网面板:", origin + "/chat", "\nDot MCP:", origin + "/mcp", "\n授权密码:", password, "\n公网主控:", origin + server.ORCHESTRATOR_PATH, "\n本地主控:", LOCAL,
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
