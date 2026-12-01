# PocketForge

PocketForge is an evidence-gated controller for running small coding models on
memory-constrained computers. It admits model calls only when the current
resource envelope is safe, falls back to safer contexts, verifies generated
patches, rejects test contamination, and stops repeated semantic failures.

## Requirements

- Python 3.10+
- Ollama
- A local model such as `qwen3:1.7b` or `qwen2.5-coder:1.5b`

## Quick start

```powershell
ollama serve
ollama pull qwen3:1.7b
python -m pytest research\ecs -q
python research\ecs\safe_coding_session.py `
  research\benchmarks\dev_tasks\t04_average `
  --output-dir results\demo `
  --model qwen3:1.7b `
  --context-tokens 512 `
  --context-ladder 512 `
  --max-repairs 2 `
  --min-headroom-bytes 2000000000
```

The controller may return `resource_gate_block`. That is an intentional safe
refusal when memory is too low; it does not start the model in that case.

## Scope and limitations

This is a command-line research prototype for controlled Python tasks, not a
general IDE replacement. Small models can still make semantic mistakes. See
`research/RESULTS.md` and the selected records under `research/results/` for
the evidence and claim boundaries.

## License

The PocketForge source code is released under the MIT License. See
[LICENSE](LICENSE). Ollama, Qwen model weights, and any other third-party
software or model assets have their own licenses and are not relicensed by
this repository; review those licenses before redistribution or commercial
use.
