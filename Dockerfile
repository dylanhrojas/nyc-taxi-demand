FROM python:3.14-slim

# uv binary from the official image
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY src/ src/
COPY tests/ tests/
RUN uv sync --locked

CMD ["uv", "run", "pytest"]
