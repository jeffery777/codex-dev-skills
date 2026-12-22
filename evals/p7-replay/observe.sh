#!/bin/sh
# The caller retains stdout outside the source tree. No unsandboxed fallback.
set -eu
cd "$(dirname "$0")/../.."
python=$(./scripts/project-python -B -c 'import sys; print(sys.executable)')
exec /usr/bin/env -i PATH=/usr/bin:/bin CODEX_PROJECT_PYTHON="$python" \
  P7_ISOLATION=macos-read-only-offline /usr/bin/sandbox-exec \
  -p '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (literal "/dev/null"))' \
  ./scripts/project-python -B evals/p7-replay/replay.py --observe
