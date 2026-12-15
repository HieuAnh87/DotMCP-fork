# DotMCP Installation & Connection

English | [中文](setup.zh-CN.md)

Download and unpack the [DotMCP main branch](https://github.com/gulagala001/DotMCP/archive/refs/heads/main.zip). You need a ChatGPT account that supports Dot, custom MCP connectors, MCP Events, and native sub-agents, plus a local client that supports MCP.

## Launch

[Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel) is used by default; ngrok is not needed. Install and log in to Tailscale, install [uv](https://docs.astral.sh/uv/getting-started/installation/), and unpack the project. Once the terminal is up, tasks can be managed in the browser.

1. Run the following command in a terminal the first time and approve Funnel when prompted. It exposes local port 18788 to the internet — first make sure nothing else is using that port. If other Funnel services already exist, check their configuration to avoid overwriting them.

   ```sh
   tailscale funnel --bg 18788
   ```

2. Run the following command in the project directory. On first launch, paste the HTTPS root URL printed in the previous step, for example `https://device.example.ts.net`. The program saves the address and does not check whether the tunnel is online.

   ```sh
   uv run dot.py
   ```

3. Keep the window running. After a restart, repeating the launch command from step 2 is usually enough. If the address changes, delete `.data/funnel`, start again, and update the Dot connection. The approval password is generated once on first launch and stored in `.data/password`; every later launch reuses it — it does **not** rotate. (An `APPROVAL_PASSWORD` environment variable, if set, takes precedence.) To rotate the password, stop DotMCP, delete `.data/password`, and start again.

**Stop sharing**: Ctrl+C only stops DotMCP. The background Funnel keeps forwarding the port and resumes after a restart. When you no longer need it, run `tailscale funnel --https=443 off` (first confirm nothing else uses that HTTPS listener) and verify with `tailscale funnel status`.

### ngrok alternative

Without Tailscale, run `uv run --extra ngrok dot.py ngrok` and enter your [ngrok Authtoken](https://dashboard.ngrok.com/get-started/your-authtoken) on first launch. Existing ngrok users can keep using this command. The free plan has [traffic limits and a browser interstitial page](https://ngrok.com/docs/pricing-limits/free-plan-limits).

## Docker + Cloudflare Tunnel (public deployment)

For an always-on public deployment, run DotMCP as two containers: the server and a `cloudflared` sidecar that fronts it. You need Docker and a Cloudflare account with a domain (zone) on it. The containers run as uid/gid `1000:1000`.

1. **Create the tunnel** (once). With `cloudflared` installed and `cloudflared tunnel login` done, create the tunnel and copy its credentials file into the project:

   ```sh
   cloudflared tunnel create dotmcp
   cp ~/.cloudflared/<tunnel-id>.json cloudflared/tunnel.json
   chmod 600 cloudflared/tunnel.json
   ```

2. **Set the tunnel ID.** Copy `.env.example` to `.env` in the project root and fill in `CLOUDFLARE_TUNNEL_ID` with the tunnel UUID from step 1. The compose file requires this variable — `docker compose up` fails fast with a clear error if it is missing.

3. **Route a public hostname to the server.** In the Cloudflare Zero Trust dashboard (Networks → Tunnels → your tunnel → Public Hostname), add a hostname for your domain with service `http://server:18788`. Alternatively use a local `config.yml` with the same ingress rule.

4. **Prepare the `.data` directory.** Both containers run as uid/gid 1000, and the server writes its SQLite database, bearer token, approval password, and files there. A fresh clone has no `.data` directory; create it writable by uid 1000, or the server fails with permission errors:

   ```sh
   mkdir -p .data && sudo chown 1000:1000 .data
   ```

5. **Start and verify.**

   ```sh
   docker compose up -d
   docker compose logs -f server   # launch banner prints the panel URL and approval password
   ```

   The panel is at `https://<your-domain>/chat` and the Dot MCP address at `https://<your-domain>/mcp`. The approval password lives in `.data/password` and persists across restarts and container rebuilds. Stop with `docker compose down` (data survives, it lives in `.data/`).

## Local task panel and CLI

Open the [DotMCP panel](http://127.0.0.1:18787/chat) and enter the approval password shown in the launch window (it is also stored in `.data/password`). It supports live chat, conversation history, batch and sub-agent details, answering questions, follow-up instructions, cancellation, attachment downloads, Markdown export, and light/dark themes. The panel and the orchestrator API are served twice: locally on port 18787, and publicly through the tunnel on port 18788 — the panel at `https://<your-domain>/chat` and the orchestrator at `https://<your-domain>/mcp/orchestrator`. The public copies are protected by the approval password, but anyone who learns the URL reaches the login page, so treat the domain as semi-public and keep the password strong. Port 18787 itself stays local-only; never share it with the internet.

An optional CLI tool supports dispatching, waiting, viewing history, uploading files, and calling MCP tools.

```sh
uv run dot_mcp_cli.py threads
uv run dot_mcp_cli.py --help
```

## Connect Dot in ChatGPT

DotMCP connects two ends: **Dot in ChatGPT receives tasks, while a local client such as Codex dispatches them.**

First, open ChatGPT in a web browser and go to **Plugins → ＋ → Add custom MCP server**. Seeing the form first makes the steps below concrete; if you already have a server address, skip to step 3. Running only `codex mcp add` does **not** add the plugin to ChatGPT.

> **Can't find the entry?** The newer plugins page does not require enabling developer mode first. The [OpenAI Help Center](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) does not guarantee availability for Plus personal accounts — confirm your account and workspace have permission to add connectors.

1. Go back to ChatGPT web, open **Plugins → ＋ → Add custom MCP server**.
2. For the name enter `DotMCP`, and choose **Server URL** as the connection type.
3. Paste the full **Dot MCP** address shown in the launch window, for example `https://device.example.ts.net/mcp`. It must include `/mcp`.
4. Choose **OAuth** authentication, read and confirm the risk notice, then click **Create as a plugin**. During authorization, verify that the domain is yours and enter the approval password shown in the terminal.
5. Enable DotMCP in your Dot and send the following instruction.

> Please subscribe to task.dispatched on this connection. When an event arrives, use get_pending_runs to inspect the batch; for ordinary messages use get_pending_tasks and reply with dot_reply. For batch tasks, launch native sub-agents as described in the execution notes and report back with agent_start and agent_complete. Do not enable paid services. If you lack a capability, notify the orchestrator with agent_ask.

To confirm the subscription succeeded, open another terminal in the project directory and run `uv run dot_mcp_cli.py mcp list_subagents`. If `active_dot_subscriptions` is 0, confirm your Dot supports MCP Events and subscribe again.

## Connect a local client

**Codex CLI** users can dispatch from their own project directory. Run the following (replace the path with your unpacked project directory; Windows accepts `C:/Tools/DotMCP`), then open a new session. Keep the original service window running.

```sh
codex mcp add dot -- uv run --directory "C:/Tools/DotMCP" dot.py stdio
```

**Other clients** can use either of the following.

Clients that support stdio can be configured as follows. Replace it with the absolute path of the unpacked directory; on Windows you can write C:/Tools/DotMCP.

```json
{
  "mcpServers": {
    "dot": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/DotMCP", "dot.py", "stdio"]
    }
  }
}
```

With Streamable HTTP, the address is `http://127.0.0.1:18787/mcp/orchestrator` and the Bearer token comes from the local `.data/client`. Only fill it in for trusted clients. There is no need to configure both transports.

Send the following request to the local orchestrator.

> First call list_subagents to check active_dot_subscriptions. If it is 0, stop and remind me to re-subscribe. Otherwise use spawn_subagents to dispatch two independent pure-reasoning tasks computing 17×19 and 23×29, collect them with wait_subagents and report the actual results.

Public connections and Dot auto-wake have not yet been verified on real machines. The expected results are 323 and 667. The subscription count only means an unexpired record exists locally; connectivity is confirmed once actual results arrive. The computer must stay online. Re-subscribe when the subscription expires, and reconnect when the approval expires.

## Optional: auto-approve subagent questions

Set `DOT_AUTO_APPROVE=1` (in `.env` for Docker deployments, or in the launch environment for local runs) to run dispatches without confirming each subagent question. When enabled:

- Every dispatch prompt gains a standing note that file reads/writes and terminal operations are pre-approved by the user, so subagents execute directly and only ask via `agent_ask` for sensitive actions such as logins, payments, emails, and system permission dialogs.
- The server auto-answers blocking `agent_ask` questions as the user (the control is recorded with owner provenance, so it reads as coming from the user), up to 3 auto-answers per subagent; after that, questions are left for you to answer in the panel.

Trade-off: subagents proceed without human confirmation, so enable this only in environments you trust with file and terminal access.

## Data and limitations

For single-person use only. The selected tunnel forwards the Dot-side MCP and OAuth traffic as well as the public panel and orchestrator; tasks and attachments are sent to Dot. Do not submit sensitive information. Port 18787 stays local-only. The `.data` directory in the project folder stores credentials, tasks, and files in plaintext — do not share, sync, or commit it. Exit with Ctrl+C (or `docker compose down` when running under Docker).

This repository does not include the local computer-control component. Models and execution environments depend on your account.

For offline tests, run `uv run python -m unittest`.
