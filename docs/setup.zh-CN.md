# DotMCP 安装与连接

[English](setup.md) | 中文

下载并解压 [DotMCP 主分支](https://github.com/gulagala001/DotMCP/archive/refs/heads/main.zip)。你需要一个支持 Dot、自定义 MCP、MCP Events 和原生子代理的 ChatGPT 账号，以及支持 MCP 的本地客户端。


## 启动

默认使用 [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel)，无需 ngrok。安装并登录 Tailscale，安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，解压项目。终端启动后可在浏览器管理任务。

1. 首次在终端运行以下命令，按提示批准 Funnel。它会把本机 18788 端口公开到互联网，请先确认该端口未被其他程序使用。已有其他 Funnel 服务时请先检查配置，避免覆盖。

   ```sh
   tailscale funnel --bg 18788
   ```

2. 在项目目录运行以下命令，首次粘贴上一步输出的 HTTPS 根地址，例如 `https://device.example.ts.net`。程序保存地址，不检查隧道在线状态。

   ```sh
   uv run dot.py
   ```

3. 保持窗口运行。重启后通常只需重复第二步的启动命令。地址变更时删除 `.data/funnel` 再启动并更新 Dot 连接。授权密码只在首次启动时生成一次，存放在 `.data/password`，之后每次启动都复用——**不会**轮换。（设置了 `APPROVAL_PASSWORD` 环境变量时以环境变量为准。）想更换密码，先停止 DotMCP，删除 `.data/password`，再重新启动。

**停止共享**：Ctrl+C 只结束 DotMCP。后台 Funnel 会持续转发该端口并在重启后恢复。不再使用时执行 `tailscale funnel --https=443 off`（确认此 HTTPS 监听没有其他用途），用 `tailscale funnel status` 核对。

### 备选 ngrok

不使用 Tailscale 时运行 `uv run --extra ngrok dot.py ngrok`，首次输入自己的 [ngrok Authtoken](https://dashboard.ngrok.com/get-started/your-authtoken)。已有 ngrok 用户继续使用此命令即可。免费版有[流量限制和浏览器提示页](https://ngrok.com/docs/pricing-limits/free-plan-limits)。

## Docker + Cloudflare Tunnel（公网部署）

需要全天候公网服务时，可以用两个容器运行 DotMCP：服务器本体和一个前置的 `cloudflared` sidecar。需要 Docker，以及一个绑定了域名（zone）的 Cloudflare 账号。两个容器都以 uid/gid 1000 运行。

1. **创建隧道**（一次性）。安装 `cloudflared` 并完成 `cloudflared tunnel login` 后，创建隧道并把凭证文件复制进项目：

   ```sh
   cloudflared tunnel create dotmcp
   cp ~/.cloudflared/<tunnel-id>.json cloudflared/tunnel.json
   chmod 600 cloudflared/tunnel.json
   ```

2. **填写隧道 ID。** 把项目根目录的 `.env.example` 复制为 `.env`，填入第一步得到的隧道 UUID `CLOUDFLARE_TUNNEL_ID`。compose 文件强制要求该变量——缺失时 `docker compose up` 会立刻报错退出。

3. **把公网域名指向服务器。** 在 Cloudflare Zero Trust 控制台（Networks → Tunnels → 你的隧道 → Public Hostname）为你的域名添加一条记录，服务地址填 `http://server:18788`。也可以用本地 `config.yml` 写同样的 ingress 规则。

4. **准备 `.data` 目录。** 两个容器都以 uid/gid 1000 运行，服务器会把 SQLite 数据库、Bearer 令牌、授权密码和文件写在这个目录。新克隆的仓库没有 `.data` 目录；先创建并让 uid 1000 可写，否则服务器会因权限错误启动失败：

   ```sh
   mkdir -p .data && sudo chown 1000:1000 .data
   ```

5. **启动并验证。**

   ```sh
   docker compose up -d
   docker compose logs -f server   # 启动横幅会打印面板地址和授权密码
   ```

   面板在 `https://<你的域名>/chat`，Dot MCP 地址在 `https://<你的域名>/mcp`。授权密码存放在 `.data/password`，重启和重建容器都不会改变。停止用 `docker compose down`（数据保留在 `.data/`）。

## 本地任务面板与命令行

打开 [DotMCP 面板](http://127.0.0.1:18787/chat)，输入启动窗口的授权密码（也存放在 `.data/password`）。支持实时对话、历史记录、批次及子代理详情、答复提问、补充指令、取消、附件下载、Markdown 导出和深浅色切换。面板和主控 API 有两份入口：本机 18787 端口一份，公网隧道 18788 端口一份——面板在 `https://<你的域名>/chat`，主控在 `https://<你的域名>/mcp/orchestrator`。公网入口由授权密码保护，但任何知道地址的人都能打开登录页，请把域名当作半公开信息并保持密码强度。18787 端口本身仅在本机监听，不要共享到公网。

可选命令行工具支持发送、等待、查看记录、上传文件及调用 MCP 工具。

```sh
uv run dot_mcp_cli.py threads
uv run dot_mcp_cli.py --help
```

## 连接 ChatGPT 中的 Dot

DotMCP 需要接两端。**ChatGPT 里的 Dot 接收任务，本地 Codex 等客户端派发任务。**

先在电脑上打开 ChatGPT 网页版，进入 **Plugins（插件）→ ＋ → Add custom MCP server（添加自定义 MCP 服务器）**。看到表单后，按下面的步骤填写。已有地址可直接跳到第 3 步。只运行 `codex mcp add` 不会给 ChatGPT 添加插件。

> **找不到入口？** 新版插件页无需先开开发者模式。[OpenAI 帮助中心](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)未保证 Plus 个人账号可用。请确认当前账号和工作区有添加权限。

1. 回到 ChatGPT 网页版，打开 **Plugins → ＋ → Add custom MCP server**。
2. 名称填 `DotMCP`，连接方式选 **Server URL**。
3. 粘贴启动窗口里 **Dot MCP** 后面的完整地址，例如 `https://device.example.ts.net/mcp`。这里要带 `/mcp`。
4. 认证选 **OAuth**，阅读并确认风险提示，点击 **Create as a plugin**。授权时核对域名，输入启动窗口显示的授权密码。
5. 在 Dot 会话中启用 DotMCP，发送下面这段话。

> 请订阅这个连接的 task.dispatched。收到事件后用 get_pending_runs 查看批次，普通消息用 get_pending_tasks 领取并用 dot_reply 回复。批次任务按执行端说明启动原生子代理，使用 agent_start 和 agent_complete 回报。不要启用付费服务。缺少能力时用 agent_ask 告知主控。

想确认订阅是否成功？在项目目录另开终端，运行 `uv run dot_mcp_cli.py mcp list_subagents`。如果 `active_dot_subscriptions` 为 0，请确认 Dot 支持 MCP Events 并重新订阅。

## 连接本地客户端

**Codex CLI** 用户把路径换成自己的项目目录，执行下面的命令，再打开新会话。保持原来的服务窗口运行。

```sh
codex mcp add dot -- uv run --directory "C:/Tools/DotMCP" dot.py stdio
```

**其他客户端** 任选下面一种方式。

支持 stdio 的客户端可以配置如下。替换为解压目录的绝对路径，Windows 可写成 C:/Tools/DotMCP。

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

使用 Streamable HTTP 时，地址为 `http://127.0.0.1:18787/mcp/orchestrator`，Bearer 令牌取自本机 `.data/client`。只在可信客户端填写。无需同时配两种方式。

向本地主控发送以下请求。

> 先调用 list_subagents 检查 active_dot_subscriptions。为 0 就停止并提醒我重新订阅。否则用 spawn_subagents 派两个独立的纯推理任务，分别计算 17×19 和 23×29，使用 wait_subagents 回收并报告实际结果。

公网连接和 Dot 自动唤醒尚未完成实机验证。预期结果为 323 和 667。订阅计数仅代表本地有未到期记录，收到实际结果才算连通。电脑需保持在线。订阅过期请重新订阅，授权过期请重新连接。

## 可选：自动批准子代理提问

设置 `DOT_AUTO_APPROVE=1`（Docker 部署写入 `.env`，本地启动写入启动环境）即可免去逐条确认子代理提问。开启后：

- 每条派发提示词都会附加一段预授权说明：文件读写与终端操作已获用户预先批准，子代理直接执行，仅登录、付款、发邮件、系统权限弹窗等敏感动作才通过 agent_ask 提问。
- 服务端会以用户名义自动答复阻塞式 agent_ask 提问（控制指令按所有者来源记录，显示为“来自用户的答复提问”），每个子代理最多自动答复 3 次；之后的提问仍留给用户在面板中处理。

权衡：子代理将在无人确认的情况下继续执行，请只在信任其文件与终端权限的环境里开启。

## 数据与限制

仅供单人自用。所选隧道转发 Dot 端的 MCP 与 OAuth 流量，同时也转发公网面板和主控；任务和附件会传给 Dot。请勿提交敏感信息。18787 端口只在本机使用。项目目录下的 .data 存有明文凭据、任务和文件，请勿共享、同步或提交。退出用 Ctrl+C（Docker 部署时用 `docker compose down`）。

本仓库不包含本地电脑控制组件。模型和执行环境由账户决定。

离线测试可运行 `uv run python -m unittest`。
