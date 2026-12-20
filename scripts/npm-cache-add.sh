#!/usr/bin/env bash
# Put the mirrored @midnight-ntwrk / @midnightntwrk tarballs into the local npm cache, keyed by
# their integrity hash, so `npm ci --prefer-offline` installs them without the npm registry.
# Use when the registry no longer serves one of them:
#
#   scripts/npm-cache-add.sh
#   cd <project> && npm ci --prefer-offline
set -euo pipefail
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../npm" && pwd)"
for tgz in "$dir"/*.tgz; do
    npm cache add "$tgz" >/dev/null
done
echo "added $(ls "$dir"/*.tgz | wc -l) tarballs to $(npm config get cache)"
