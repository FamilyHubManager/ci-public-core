#!/usr/bin/env bash
set -euo pipefail
[[ "$1" =~ ^[1-8]$ ]]
# The build context consists exclusively of the public revision and release lock.
# Include the public Git snapshot for repository contract tests.
printf 'node_modules\n' > Dockerfile.dockerignore
docker build --build-arg "SHARD=$1" --file Dockerfile --tag release-tests upstream
case "$1/$2" in
  [14]/0|[14]/1000|[14]/1990) users=("$2"); workers=4 ;;
  [235678]/all) users=(0 1000 1990); workers=2 ;;
  *) exit 2 ;;
esac
pids=()
for uid in "${users[@]}"; do
  docker run --rm --init --group-add 1000 --user "$uid:$uid" --env HOME=/tmp \
    release-tests node test-all.mjs --quick --jobs "$workers" --shard "$1/8" > "$uid.log" 2>&1 &
  pids+=("$!")
done
rc=0
for pid in "${pids[@]}"; do
  wait "$pid" || rc=1
done
for uid in "${users[@]}"; do
  echo "::group::UID $uid"
  cat "$uid.log"
  echo "::endgroup::"
done
if [[ $rc != 0 && $1 == 1 ]]; then
  docker run --rm --init --group-add 1000 --user "$2:$2" --env HOME=/tmp release-tests \
    bash -c 'node --experimental-strip-types --test web/tests/lib/*.test.mjs' || true
fi
exit "$rc"
