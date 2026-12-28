ARG BASE
FROM ${BASE}
RUN apt-get update && apt-get install -y --no-install-recommends strace python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-fund --ignore-scripts --no-audit
COPY . .
# Report helper failures even when a test uses a counter rather than throwing.
RUN grep -Fxq 'function recordFailure(entry) {' tests/helpers.mjs && \
    sed -i '/^function recordFailure(entry) {/a\  process.exitCode = 1;' tests/helpers.mjs
ENV CI=true HOME=/tmp
ENTRYPOINT ["python3","-I","/runner/observe.py"]
