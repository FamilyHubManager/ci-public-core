#!/usr/bin/env bash
set -euo pipefail
[[ "$1" =~ ^[1-8]$ ]]
# The build context consists exclusively of the public revision and release lock.
# Include the public Git snapshot for repository contract tests.
printf 'node_modules\n' > Dockerfile.dockerignore
docker build --file Dockerfile --tag release-tests upstream
pids=()
for uid in 0 1000 1990; do
  docker run --rm --init --group-add 1000 --user "$uid:$uid" --env HOME=/tmp \
    release-tests node test-all.mjs --quick --jobs 2 --shard "$1/8" > "$uid.log" 2>&1 &
  pids+=("$!")
done
rc=0
for pid in "${pids[@]}"; do
  wait "$pid" || rc=1
done
for uid in 0 1000 1990; do
  echo "::group::UID $uid"
  cat "$uid.log"
  echo "::endgroup::"
done
exit "$rc"
