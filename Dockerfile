# DotMCP server image — resolve deps dung spec trong pyproject.toml bang uv (official image cua Astral)
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
ENV UV_LINK_MODE=copy

# Layer deps truoc de build cache hieu qua
COPY pyproject.toml ./
RUN uv sync --no-install-project --no-dev

COPY dot.py server.py agent_runtime.py runtime_spec.py ./
COPY web ./web

# .data se duoc mount tu host (uid 1000) — khong chay root
USER 1000:1000
EXPOSE 18787 18788
CMD ["/app/.venv/bin/python", "dot.py"]
