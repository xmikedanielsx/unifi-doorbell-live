#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

python3 -m compileall -q custom_components

if command -v node >/dev/null 2>&1 && [ -f www/community/doorbell-live/doorbell-live-card.js ]; then
  node --check www/community/doorbell-live/doorbell-live-card.js
fi

python3 - <<'PY'
from pathlib import Path
import json
import yaml

class CheckLoader(yaml.SafeLoader):
    pass

def tagged(loader, node):
    return loader.construct_scalar(node)

for tag in ("!secret", "!input"):
    CheckLoader.add_constructor(tag, tagged)

for path in Path('.').rglob('*.json'):
    json.loads(path.read_text())

for path in [*Path('.').rglob('*.yaml'), *Path('.').rglob('*.yml')]:
    yaml.load(path.read_text(), Loader=CheckLoader)

print('checks passed')
PY
