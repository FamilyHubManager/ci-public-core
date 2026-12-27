FROM node:22-bookworm@sha256:9e8b1147e80ab337b0f2f41bfac690fea276ca07260da6131096cee403152d63
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-fund --no-audit
COPY . .
RUN groupadd -g 1990 tester && useradd -u 1990 -g tester -m tester && \
    git config --system --add safe.directory /app && chgrp -R node /app && chmod -R g+rwX /app
ENV CI=true
