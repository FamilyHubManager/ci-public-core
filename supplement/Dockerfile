ARG BASE
FROM ${BASE} AS runtime
FROM release-tools
COPY --from=runtime /usr/local/bin/node /usr/local/bin/node
RUN node --version && if command -v git; then git config --system --add safe.directory /app; fi
