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

3. Keep the window running. After a restart, repeating the launch command from step 2 is usually enough. If the address changes, delete `.data/funnel`, start again, and update the Dot connection. A new approval password is generated on every launch.

**Stop sharing**: Ctrl+C only stops DotMCP. The background Funnel keeps forwarding the port and resumes after a restart. When you no longer need it, run `tailscale funnel --https=443 off` (first confirm nothing else uses that HTTPS listener) and verify with `tailscale funnel status`.

### ngrok alternative

Without Tailscale, run `uv run --extra ngrok dot.py ngrok` and enter your [ngrok Authtoken](https://dashboard.ngrok.com/get-started/your-authtoken) on first launch. Existing ngrok users can keep using this command. The free plan has [traffic limits and a browser interstitial page](https://ngrok.com/docs/pricing-limits/free-plan-limits).

## Local task panel and CLI

Open the [DotMCP panel](http://127.0.0.1:18787/chat) and enter the approval password shown in the launch window. It supports live chat, conversation history, batch and sub-agent details, answering questions, follow-up instructions, cancellation, attachment downloads, Markdown export, and light/dark themes. The panel and the orchestrator API are served locally only — do not share port 18787 with the public internet.

An optional CLI tool supports dispatching, waiting, viewing history, uploading files, and calling MCP tools.

```sh
uv run dot_mcp_cli.py threads
uv run dot_mcp_cli.py --help
```

## Connect Dot

In ChatGPT, add a custom MCP connector and paste the **Dot MCP** address shown in the terminal (it ends in /mcp), choosing OAuth. After confirming it is your own domain, enter the approval password shown in the terminal on the authorization page. Enable the connection in your Dot and send the following instruction.

> Please subscribe to task.dispatched on this connection. When an event arrives, use get_pending_runs to inspect the batch; for ordinary messages use get_pending_tasks and reply with dot_reply. For batch tasks, launch native sub-agents as described in the execution notes and report back with agent_start and agent_complete. Do not enable paid services. If you lack a capability, notify the orchestrator with agent_ask.

## Connect a local client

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

## Data and limitations

For single-person use only. The selected tunnel forwards the Dot-side MCP and OAuth traffic; tasks and attachments are sent to Dot. Do not submit sensitive information. The orchestrator port is for local use only. The `.data` directory in the project folder stores credentials, tasks, and files in plaintext — do not share, sync, or commit it. Exit with Ctrl+C.

This repository does not include the local computer-control component. Models and execution environments depend on your account.

For offline tests, run `uv run python -m unittest`.
