FROM node:22.16.0-bookworm-slim
WORKDIR /app
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund && npx playwright install --with-deps chromium
COPY pyproject.toml requirements.lock.txt ./
COPY pageforge ./pageforge
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -c requirements.lock.txt -e .
COPY sandbox ./sandbox
COPY evals ./evals
ENV PATH="/opt/venv/bin:$PATH" PAGEFORGE_ROOT=/app PAGEFORGE_RUNTIME=/app/runtime PF_CONTAINER=1
RUN useradd -u 10001 -m forge && mkdir -p /app/runtime && chown -R forge:forge /app/runtime
USER forge
CMD ["uvicorn", "pageforge.api:app", "--host", "0.0.0.0", "--port", "8078"]
