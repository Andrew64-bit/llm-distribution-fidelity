#!/bin/bash
# New local reproduction; intentionally explicit, no model downloads.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ $# != 2 || $1 != --execute || $2 != local-runs/S08-* || -e $2 ]];then
 echo "Usage: $0 --execute local-runs/S08-new-name (new path only)" >&2; exit 2
fi
# Deliberately pin the runtime used for this study before data.
llama-cli --version 2>&1 | grep -q 'commit 620d2225c' || { echo 'different libllama build: create a distinct protocol';exit 1; }
ollama --version 2>&1 | grep -q '0.40.11' || { echo 'different Ollama build';exit 1; }
mkdir -p "$2"
export S08_OUTPUT="$2"
P=experiments/08-presampler-logits
PYTHONDONTWRITEBYTECODE=1 python3 "$P/prepare.py"
/usr/bin/clang++ -O2 -std=c++17 -I/opt/homebrew/opt/llama.cpp/include -I/opt/homebrew/opt/ggml/include "$P/extract.cpp" -L/opt/homebrew/opt/llama.cpp/lib -Wl,-rpath,/opt/homebrew/opt/llama.cpp/lib -lllama -o "$2/extract"
python3 - "$2" <<'PY'
import json,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])
d={'rendered':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted((p/'rendered').glob('*.txt'))},
   'extract_source_sha256':hashlib.sha256(Path('experiments/08-presampler-logits/extract.cpp').read_bytes()).hexdigest(),
   'llama_library_sha256':hashlib.sha256(Path('/opt/homebrew/opt/llama.cpp/lib/libllama.0.7.0.dylib').read_bytes()).hexdigest(),
   'extract_binary_sha256':hashlib.sha256((p/'extract').read_bytes()).hexdigest(),
   'assumption':'exact current render bytes, historical ordered input IDs unavailable; no sampler, independent contexts'}
assert len(d['rendered'])==12
with (p/'readout-plan.json').open('x') as out:json.dump(d,out,indent=2)
PY
"$2/extract" "$HOME/.ollama/models/blobs/sha256-6a0746a1ec1aef3e7ec53868f220ff6e389f6f8ef87a01d77c96807de94ca2aa" "$2/llama3" "$2"/rendered/llama3_latest--*.txt 2>"$2/llama3-runtime.log"
"$2/extract" "$HOME/.ollama/models/blobs/sha256-a3de86cd1c132c822487ededd47a324c50491393e6565cd14bafa40d0b8e686f" "$2/qwen3" "$2"/rendered/qwen3_8b--*.txt 2>"$2/qwen3-runtime.log"
PYTHONDONTWRITEBYTECODE=1 python3 "$P/analyze.py" --raw "$2" --out "$2/summary.json"
