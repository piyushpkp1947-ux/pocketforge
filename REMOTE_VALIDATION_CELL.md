# One-cell remote validation

After attaching the latest `reflexlabs` dataset and copying it to
`/kaggle/working/repo`, start Ollama and run this cell. It tests the same task
under two open models at the safe 512-token context and writes separate JSON
records.

```python
import json, subprocess, time, shutil, urllib.request
from pathlib import Path

ollama = shutil.which("ollama") or "/usr/local/bin/ollama"
if not Path(ollama).exists():
    subprocess.run(["apt-get", "update", "-qq"], check=True)
    subprocess.run(["apt-get", "install", "-y", "-qq", "zstd"], check=True)
    subprocess.run("curl -fsSL https://ollama.com/install.sh | sh", shell=True, check=True)
    ollama = shutil.which("ollama") or "/usr/local/bin/ollama"

def api_ready():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False

if not api_ready():
    subprocess.Popen([ollama, "serve"], stdout=open("/tmp/ollama.log", "w"),
                     stderr=subprocess.STDOUT)
    for _ in range(30):
        if api_ready():
            break
        time.sleep(1)
    assert api_ready(), "Ollama API did not become ready; inspect /tmp/ollama.log"

for model in ("qwen3:1.7b", "qwen2.5-coder:1.5b"):
    subprocess.run([ollama, "pull", model], check=True)

repo = Path("/kaggle/working/repo")
if not repo.exists():
    source = Path("/kaggle/input/datasets/piyushkumarpati/reflexlabs")
    assert source.exists(), f"Attach the reflexlabs dataset; missing {source}"
    shutil.copytree(source, repo)
task = "research/benchmarks/dev_tasks/t04_average"
for model, tag in (("qwen3:1.7b", "qwen3"), ("qwen2.5-coder:1.5b", "qwen25")):
    subprocess.run([
        "python", "research/ecs/safe_coding_session.py", task,
        "--output-dir", f"research/results/remote_{tag}_t04",
        "--model", model, "--context-tokens", "512",
        "--context-ladder", "512", "--max-repairs", "2",
        "--min-headroom-bytes", "2000000000",
    ], cwd=repo, check=True)

print("Remote validation completed; inspect research/results/remote_*_t04/")
```

This is the first cross-model validation milestone; it is not required for
ordinary local development.
