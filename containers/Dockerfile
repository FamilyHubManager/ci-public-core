FROM node:24-bookworm@sha256:94e2ee3f505eff24c7ce2b866a6df9285f9652c42c9beefd1070ec3effc13e1f
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-fund --no-audit
# Only the inline web suites launch the Chrome channel.
ARG SHARD
RUN if [ "$SHARD" = 1 ]; then ./node_modules/.bin/playwright install chrome && /opt/google/chrome/chrome --version; fi
COPY . .
RUN groupadd -g 1990 tester && useradd -u 1990 -g tester -m tester && \
    git config --system --add safe.directory /app && chgrp -R node /app && chmod -R g+rwX /app
ENV CI=true
