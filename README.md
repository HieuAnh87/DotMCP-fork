# DotMCP

English | [中文](README.zh-CN.md)

**DotMCP lets your main agent call ChatGPT Dot's native sub-agents through MCP, as if they were local sub-agents.**

The main agent can put several sub-agents to work in different environments at the same time and bring the results back into the current conversation. For example, when debugging an issue that only appears after an upgrade, you can just say:

> Dispatch one sub-agent to run the failing tests in my local project, another to reproduce the issue with a minimal example on a clean cloud computer, and a third to check the new version's docs in a browser. Compare the three results and tell me where the problem is.

[Download source](https://github.com/gulagala001/DotMCP/archive/refs/heads/main.zip) · [Installation & connection](docs/setup.md)

## Where can sub-agents work?

- **Local Mac or Windows**: read and write code in authorized project directories, run tests.
- **Cloud computer**: run scripts and build test environments in isolation, and verify findings in the browser alongside.
- **Cloud browser**: consult official documentation and check version changes.
- **Pure reasoning**: no network, no computer — review proposals or work through problems independently.

The main agent can pick the environment for each sub-agent, or let Dot choose. The environments actually available depend on your account and connected tools. **Local execution requires connecting and authorizing a computer-control tool separately**; DotMCP does not include that component.

## Have your main agent review code with two sub-agents

In your project, tell the main agent:

> Use DotMCP to call two sub-agents to review this cart change. One checks whether existing behavior is affected, the other looks for missed test cases. Re-check their findings against the code and tell me what to fix before merging, in priority order.

The main agent can send the relevant files to both sub-agents and follow the progress of each. To see how far each one has gotten, open the [local panel](http://127.0.0.1:18787/chat). The screenshots below use demo data.

![Cart code review in progress, compatibility check still running, test coverage waiting for a reply](docs/images/tasks.png)

The test-coverage sub-agent asks whether to also cover automatic retries after network timeouts. The main agent can answer directly, and you can add requirements in the panel. The compatibility check keeps running meanwhile.

![Asking the sub-agent in the sidebar to also test automatic retries after network timeouts](docs/images/reply.png)

## What can the main agent do?

- **Dispatch tasks**: up to 6 sub-agents at once, each with its own model, thinking effort, and execution environment.
- **Track progress**: read each sub-agent's replies, answer follow-up questions, and add requirements or cancel at any time.
- **Exchange files**: hand materials to a specific sub-agent and download the files it returns.

You can also replay past conversations in the local panel, or export an entire conversation as Markdown.

![Replaying Dot's cart test checklist in dark mode](docs/images/chat.png)

## Getting started

You need a ChatGPT account with access to Dot native sub-agents and MCP event subscriptions, plus a local client that supports MCP. Connect once following the [installation guide](docs/setup.md); afterwards, run `uv run dot.py` in the project directory to start. For an always-on public deployment, a Docker + Cloudflare Tunnel setup is documented in the same guide.

Tailscale Funnel is used by default; ngrok is also available. No server or domain purchase required. DotMCP itself does not call any paid inference APIs — available models and quota depend on your account.
