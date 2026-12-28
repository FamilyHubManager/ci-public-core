FROM node:24-bookworm@sha256:94e2ee3f505eff24c7ce2b866a6df9285f9652c42c9beefd1070ec3effc13e1f
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-fund --no-audit
# Only the inline web suites launch the Chrome channel.
ARG SHARD
RUN set -eu; if [ "$SHARD" = 1 ]; then \
    curl -fsS --retry 3 https://dl.google.com/linux/chrome/deb/pool/main/g/google-chrome-stable/google-chrome-stable_159.0.8154.112-1_amd64.deb -o /tmp/chrome.deb; \
    echo "41145cd1d7b45a1e6138cb5dd57af3ceadd500693c011638c9befc8be8cede84  /tmp/chrome.deb" | sha256sum -c -; \
    apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends /tmp/chrome.deb; \
    rm /tmp/chrome.deb; \
    /opt/google/chrome/chrome --version; \
    fi
COPY . .
RUN test "$(grep -Fc 'if (counts) absorbResults(counts, rel);' test-all.mjs)" = 1 && \
    sed -i '/if (counts) absorbResults(counts, rel);/a\      if (import.meta.url === "file:///app/test-all.mjs") console.log("PUBLIC-COUNTS", rel, counts?.passed, counts?.failed, counts?.warnings, r.status, Boolean(r.timedOut));' test-all.mjs && \
    node --check test-all.mjs
RUN groupadd -g 1990 tester && useradd -u 1990 -g tester -m tester && \
    git config --system --add safe.directory /app && chgrp -R node /app && chmod -R g+rwX /app
ENV CI=true
