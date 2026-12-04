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
   [TUTAR Studio](http://127.0.0.1:8732/). On macOS, `studio/start-studio.command`
   starts the app on the same port.
4. Ask: **Wan 3.0’ın TUTAR’da genel karakteri koruma oranı kaç?** The
   verified demo fetches **92.1%** from the bundled SQLite data.

To run the published merged GGUF, place it and the included Modelfile in the
same directory. Register it there with
`ollama create tutar-qwen-q4km -f Modelfile`. From the Studio checkout, run
`TUTAR_QWEN_MODEL=tutar-qwen-q4km TUTAR_PORT=8732 python3 studio/studio.py`.
You can also set `TUTAR_QWEN_MODEL=qwen3:4b-instruct` to try the base model.

## Unified Studio

The local interface now accepts benchmark questions, verified credit lookups, image/clip comparison and optional voice in one conversation. Clip comparison samples frames; it does not listen to the clip or guarantee identity consistency. Frame comparison needs Pillow and a local vision model. Microphone transcription uses `whisper-cli` and the file named by `TUTAR_WHISPER_MODEL`; read-aloud currently uses macOS `say`. These optional components do not affect benchmark lookup.

If Ollama is unavailable, Studio can optionally talk to a locally managed llama.cpp text-model router bound to `127.0.0.1:8738`. Set `TUTAR_TEXT_RUNTIME=llama-router` and point `TUTAR_TEXT_KEY_FILE` to a private local file containing the router API key. Set `TUTAR_QWEN_MODEL` and `TUTAR_LLAMA_MODEL` to the configured model aliases. Keep the router private and do not commit the key, private data or weights.

For a no-install public text-only experiment, see the [browser pilot](https://biontra.github.io/tutar-browser.html). The first model download is 2.5 GB; uploaded clips and voice are not part of that pilot.

## Architecture

```mermaid
flowchart LR
    U[Browser] --> A[Local HTTP server]
    A --> C[Verified measurement lookup]
    C <--> D[(SQLite benchmark data)]
    C --> A
    A <--> M[Ollama for conversational requests]
    A --> U
```

The server restricts tool names and arguments to the bundled schema. It reads
SQLite in read-only mode. The public example set is available to the model
through a dedicated lookup; the private evaluation set is not bundled.
Basic greetings and canonical identity answers work when a model is unavailable.
The results chart and benchmark answers use the recorded SQLite values.
Studio resolves supported measurements before responding, formats the values
directly, and asks for clarification if the metric is ambiguous.
The response-language selector uses a local translation pass and checks that
numbers, URLs and benchmark model names survive translation.
The Higgsfield comparison retrieves published example credit values for matching
durations, resolutions, and exact TUTAR model versions. It reports missing
values and never starts a generation.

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

[Download the narrated Week 5 Studio demo (35 seconds, MP4)](https://raw.githubusercontent.com/Biontra/tutar-studio/main/docs/media/studio-demo-week5.mp4). It shows a model-driven benchmark lookup, an example credit query, sampled frame checks, and local voice controls. This is a recording, not a public inference endpoint. The [earlier 17-second benchmark comparison](docs/media/studio-demo.mp4) remains available.

The visual-check example uses a cropped excerpt of [Tears of Steel](https://mango.blender.org/about/), directed by Ian Hubert and produced by the Blender Foundation, under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Attribution is also visible in the recording.

- [Data provenance, split and review](docs/data-quality.md)
- [Base vs. fine-tuned evaluation and text-side spot check](docs/evaluation.md)
- [Fine-tune portfolio page](docs/fine-tune.html)
- [Current repository](https://github.com/Biontra/tutar-studio)

The local delivery directory is `outputs/delivery/`. It holds the two model
cards and adapter packages, a sanitized training release candidate, separately
held-out files, learning curves, and the Studio recording at
`evidence/studio-demo.mp4`. The portfolio page plays the bundled recording. The standalone Qwen GGUF was
also verified in Ollama 0.32.15 on December 4. Studio returned HTTP 200 and
retrieved Wan 3.0’s character retention score of 92.1% (281/305).

## Published artifacts

- [Qwen LoRA adapter](https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507)
- [Llama LoRA adapter](https://huggingface.co/Biontra/Llama-3.2-3B-TUTAR)
- [Qwen Q4_K_M GGUF](https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507-GGUF)
- [Sanitized training data, manual access approval](https://huggingface.co/datasets/Biontra/tutar-studio-conversations)

## Development

Run the local regression tests with `python3 -B -m unittest discover -s tests`.
See the [contributor notes](docs/contributor-notes.md) for filename exceptions,
Git exclusions, and the proposed licensing scope.

## License

The original Studio application source and project-authored tests are licensed under [MIT](LICENSE). Benchmark and training data (including the SQLite database), model weights and adapters, training notebooks, demo media, and third-party materials are not covered by this license. See their respective terms where applicable.
