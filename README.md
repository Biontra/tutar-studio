# TUTAR Studio

TUTAR Studio is a local assistant for a video-generation benchmark. It retrieves
recorded model results, compares prompt-following and character-retention scores,
and retrieves example checks from the public question set.

## Run locally

Requirements: Python 3.10+ and Ollama running on the same machine.

1. Install the base model with `ollama pull qwen3:4b-instruct`.
2. From a verified training export, convert the Qwen PEFT adapter to a GGUF LoRA
   adapter for Qwen3-4B-Instruct-2507. Create an Ollama Modelfile with
   `FROM qwen3:4b-instruct` and `ADAPTER /absolute/path/to/adapter.f16.gguf`.
   Register it with `ollama create tutar-qwen -f Modelfile`.
3. Start the web app with `TUTAR_PORT=8732 python3 studio/studio.py` and open
   [TUTAR Studio](http://127.0.0.1:8732/). On macOS, `studio/Baslat.command`
   starts the app on the same port.
4. Ask: **Wan 3.0’ın TUTAR’da genel karakteri koruma oranı kaç?** The
   verified demo fetches **92.1%** from the bundled SQLite data.

To try the interface with the base model before importing an adapter, set
`TUTAR_QWEN_MODEL=qwen3:4b-instruct` when starting the app. The base model and
the fine-tuned model are separate configurations.

## Architecture

```mermaid
flowchart LR
    U[Browser] --> A[Local HTTP server]
    A --> M[Ollama model]
    M --> C[Validated tool request]
    C --> D[(SQLite benchmark data)]
    D --> A
    A --> M
    M --> U
```

The server restricts tool names and arguments to the bundled schema. It reads
SQLite in read-only mode. The public example set is available to the model
through a dedicated lookup; the private evaluation set is not bundled.
Basic greetings and canonical identity answers work when a model is unavailable.
The results chart reads the original percentages and counts from SQLite.
The response-language selector uses a local translation pass and checks that
numbers, URLs and benchmark model names survive translation.
The Higgsfield comparison retrieves published example credit values for matching
durations and resolutions. It reports missing values and never starts a generation.

## Training and evaluation

The two Colab notebooks use the same 265 training conversations and 29 held-out
conversations. The held-out set contains 42 assistant turns, 12 requiring tools.
The notebooks export the LoRA adapter, per-turn predictions, and the evaluation
report. The benchmark asks about tool selection, arguments, formatting, and
unnecessary requests. This does not measure video analysis.

| Metric | Qwen base | Qwen fine-tuned | Llama base | Llama fine-tuned |
|---|---:|---:|---:|---:|
| Correct tool selection / 12 | 9 | 6 | 0 | 4 |
| Correct tool and arguments / 12 | 7 | 5 | 0 | 4 |
| Format errors / 42 | 13 | 1 | 4 | 3 |
| Unnecessary tool calls | 3 | 1 | 1 | 2 |

The current local default is fine-tuned Qwen. Its structured output became
more reliable after training, while tool selection and argument accuracy
declined on this held-out set. The Llama metrics come from the archived Colab run. The local models use
the verified Qwen and Llama LoRA adapters registered in Ollama.

## Data sources

- [TUTAR benchmark code and public results](https://github.com/Biontra/character-consistency-bench)
- [Public NEXA question examples](https://github.com/nexa-lab-ai/nexa-bench/blob/main/sorular/Biontra.csv)

The repository excludes raw conversations, training exports, model weights,
and machine-local caches.

## Delivery and evidence

[Watch the 17-second Studio demo](docs/media/studio-demo.mp4). The recording uses the Qwen LoRA and shows a real benchmark lookup in an earlier Studio layout.

- [Data provenance, split and review](docs/data-quality.md)
- [Base vs. fine-tuned evaluation and text-side spot check](docs/evaluation.md)
- [Fine-tune portfolio page](docs/fine-tune.html)
- [Current repository](https://github.com/Biontra/tutar-studio)

The local delivery directory is `outputs/delivery/`. It holds the two model
cards and adapter packages, a sanitized training release candidate, separately
held-out files, learning curves, and the Studio recording at
`evidence/studio-demo.mp4`. The portfolio page plays the bundled recording. Model and dataset URLs can be added once publication is approved.
