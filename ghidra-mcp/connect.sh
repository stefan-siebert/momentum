#!/bin/bash
set -eu
cd "$(dirname "$0")/runtime"
curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:8089/check_connection | python3 -c '
import json,sys
s=json.load(sys.stdin)
if s.get("status")!="ok" or s.get("version")!="7.2.0": sys.exit(str(s))
print(s)'
test -x "$PWD/venv/bin/bridge-mcp-ghidra"
codex mcp add momentum-ghidra -- "$PWD/venv/bin/bridge-mcp-ghidra"
codex mcp get momentum-ghidra
