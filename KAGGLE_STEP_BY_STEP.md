# Kaggle walkthrough for a first-time user

## Part A — create the research data item once

1. Open [kaggle.com](https://www.kaggle.com/) and sign in.
2. Click your profile picture, then choose **Datasets**.
3. Click **New Dataset**.
4. Upload `research_remote_bundle.zip` from this workspace.
5. Give it the name `handframe-research-bundle`.
6. Choose **Private**.
7. Click **Create**.

## Part B — create the notebook

1. Open **Code** in the left menu.
2. Click **New Notebook**.
3. In the right-side **Settings** panel, set **Accelerator** to **GPU** if a
   GPU is available. CPU is acceptable for the first smoke test.
4. Click **Add Input**, search for `handframe-research-bundle`, and attach it.

## Part C — run these cells in order

Cell 1:

```python
!mkdir -p /kaggle/working/repo
from pathlib import Path
bundles = list(Path("/kaggle/input").rglob("research_remote_bundle.zip"))
print("Found:", bundles)
assert bundles, "The private dataset is not attached yet. Use Add Input."
!unzip -q {bundles[0]} -d /kaggle/working/repo
%cd /kaggle/working/repo
!find research -maxdepth 2 -type f | head -30
```

Cell 2 — install/start Ollama and run both-model validation:

```python
from pathlib import Path
import subprocess, time, shutil, urllib.request

ollama = shutil.which("ollama") or "/usr/local/bin/ollama"
if not Path(ollama).exists():
    subprocess.run(["apt-get", "update", "-qq"], check=True)
    subprocess.run(["apt-get", "install", "-y", "-qq", "zstd"], check=True)
    subprocess.run("curl -fsSL https://ollama.com/install.sh | sh", shell=True, check=True)
    ollama = shutil.which("ollama") or "/usr/local/bin/ollama"

def ready():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False

if not ready():
    subprocess.Popen([ollama, "serve"], stdout=open("/tmp/ollama.log", "w"), stderr=subprocess.STDOUT)
    for _ in range(30):
        if ready(): break
        time.sleep(1)
assert ready(), "Ollama did not start; inspect /tmp/ollama.log"

for model in ("qwen3:1.7b", "qwen2.5-coder:1.5b"):
    subprocess.run([ollama, "pull", model], check=True)
subprocess.run(["python", "-m", "pytest", "research/ecs", "-q"], check=True)
for model, tag in (("qwen3:1.7b", "qwen3"), ("qwen2.5-coder:1.5b", "qwen25")):
    subprocess.run([
        "python", "research/ecs/safe_coding_session.py",
        "research/benchmarks/dev_tasks/t04_average",
        "--output-dir", f"research/results/remote_{tag}_t04",
        "--model", model, "--context-tokens", "512",
        "--context-ladder", "512", "--max-repairs", "2",
        "--min-headroom-bytes", "2000000000",
    ], check=True)
print("Done. Download research/results/remote_*_t04/")
```

## What to send back

In the Kaggle file browser, download both `remote_qwen3_t04` and
`remote_qwen25_t04` result folders and attach their JSON files to this chat.
Do not publish the notebook or dataset; keep the dataset private.

Do not run the full matrix until the smoke test passes. I will guide the next
cell after inspecting the first JSON result.
