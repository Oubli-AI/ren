#!/usr/bin/env bash
# Prepare the exact GitHub SDK source used by both text and Live agents: upstream python/v1.68.0
# (harness-python/v0.6.0 is the same commit), unpatched.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SDK="$ROOT/agent/api/core/harness-sdk"
REVISION=7e5722136c5ecb80fd706a0d554a1cd0839f497a
REMOTE=https://github.com/strands-agents/harness-sdk.git

if [ ! -d "$SDK" ]; then
  git clone --filter=blob:none --no-checkout "$REMOTE" "$SDK"
  git -C "$SDK" sparse-checkout set strands-py harness-py shared team site/src/content/docs/user-guide/sdk/bidi
  git -C "$SDK" checkout --detach "$REVISION"
fi

[ -d "$SDK/.git" ] || { echo "SDK path is not the expected GitHub checkout: $SDK" >&2; exit 1; }
[ "$(git -C "$SDK" remote get-url origin)" = "$REMOTE" ] || { echo "Unexpected SDK origin; refusing to change it" >&2; exit 1; }
[ "$(git -C "$SDK" rev-parse HEAD)" = "$REVISION" ] || { echo "SDK revision differs; preserve this checkout by moving it aside, then rerun. See docs/deploy-vps.md." >&2; exit 1; }
[ -z "$(git -C "$SDK" status --porcelain)" ] || { echo "SDK checkout has local changes; move it aside (do not delete local work), then rerun. See docs/deploy-vps.md." >&2; exit 1; }

echo "Strands source ready: $REVISION"
