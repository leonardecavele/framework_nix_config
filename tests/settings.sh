#!/usr/bin/env bash
# Run as the clone owner. Only a temporary copy receives test preferences.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1-} != --inside ]]; then
  exec nix-shell --pure -p gitMinimal 'python3.withPackages (ps: [ ps.textual ps.pillow ps.secretstorage ps.pytest ps.pytest-asyncio ])' \
    --run 'bash tests/settings.sh --inside'
fi
export PYTHONPATH="$PWD/tools/framework-settings" PYTHONDONTWRITEBYTECODE=1
python -m pytest -q -p no:cacheprovider tests/settings
