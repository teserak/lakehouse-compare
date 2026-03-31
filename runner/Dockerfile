FROM python:3.12-slim

# Install uv — https://docs.astral.sh/uv/guides/integration/docker/
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

# Install dependencies (venv goes to /opt/venv, outside workspace mount)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=runner/uv.lock,target=uv.lock \
    --mount=type=bind,source=runner/pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

# Place executables in the venv on PATH
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /workspace
