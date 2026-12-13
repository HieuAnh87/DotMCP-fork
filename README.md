# DotMCP

让支持 MCP 的本地客户端把任务交给你自己的 ChatGPT Dot，收到结果后继续工作。无需购买 VPS 或域名。

**实验预览** · 已离线模拟事件和两路任务回传。真实 ngrok、Dot 授权和自动唤醒尚未联调。需要账户本身支持 Dot、自定义 MCP、MCP Events 和原生子代理。程序不调用付费推理 API，不能保证账户额度、实际模型或客户端费用。超出免费额度时请停止使用。

## 启动

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，下载并解压本仓库，在项目目录打开终端。

```sh
uv run dot.py
```

首次粘贴自己的 [ngrok 免费账户 Authtoken](https://dashboard.ngrok.com/get-started/your-authtoken)，输入时不回显。程序自动建立隧道，保持窗口运行。使用同一账户的默认开发域名，重启时核对地址。授权密码每次启动更新。免费版有[流量限制和浏览器提示页](https://ngrok.com/docs/pricing-limits/free-plan-limits)。

## 连接 Dot

在 ChatGPT 添加自定义 MCP，粘贴终端显示的 **Dot MCP** 地址（以 /mcp 结尾），选择 OAuth。确认是自己的域名后，在授权页输入终端显示的授权密码。在你的 Dot 中启用该连接，发送以下指令。

> 请订阅这个连接的 task.dispatched。收到事件后用 get_pending_runs 查看任务，按执行端说明启动原生子代理，使用 agent_start 和 agent_complete 回报。不要启用付费服务。缺少能力时用 agent_ask 告知主控。

## 连接本地客户端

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

预期结果为 323 和 667。订阅计数仅代表本地有未到期记录，收到实际结果才算连通。电脑需保持在线。订阅过期请重新订阅，授权过期请重新连接。

## 数据与限制

仅供单人自用。ngrok 转发 Dot 端的 MCP 与 OAuth 流量，任务和附件会传给 Dot。请勿提交敏感信息。主控端口只在本机使用。项目目录下的 .data 存有明文凭据、任务和文件，请勿共享、同步或提交。退出用 Ctrl+C。

首版不包含本地电脑控制组件。模型和执行环境由账户决定。官方 Secure MCP Tunnel 的事件订阅兼容性未确认，本版使用 ngrok。

离线测试可运行 `uv run python -m unittest`。
