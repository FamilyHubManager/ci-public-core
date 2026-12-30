ARG BASE
FROM ${BASE}
# Ensure CLI fixtures have the same prerequisites on both Node majors.
RUN apt-get update && apt-get install -y --no-install-recommends git python3 jq ca-certificates \
    && rm -rf /var/lib/apt/lists/* && git config --system --add safe.directory /app
