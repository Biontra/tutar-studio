# TUTAR Studio

A chat assistant for comparing video-generation models using recorded benchmark results.

## Live Studio

**[Open TUTAR Studio](https://tree-stays-oops-modification.trycloudflare.com/)**

No sign-in, installation, or model download. This temporary Cloudflare preview runs while the demo host is online.

**Try in the same chat:** ask “Wan 3.0’ın TUTAR’da genel karakteri koruma oranı kaç?” to see a verified result, or ask “Seni kim yaptı?” followed by “Hangi amaçla yaptı?” to try the conversation-context fix. The live Studio also includes charts, credit queries, sampled clip checks, and voice.

| Other links | What to expect |
|---|---|
| [Watch the demo video (35 sec, MP4)](https://raw.githubusercontent.com/Biontra/tutar-studio/main/docs/media/studio-demo-week5.mp4) | A recording; no need for the live host. |
| [Run the text-only browser demo](https://biontra.github.io/tutar-browser.html) | Runs Qwen on your device; first download is about 2.5 GB. No voice or media uploads. |
| [Get the synthetic training data](docs/datasets/tutar-chat-v5/README.md) | 317 public synthetic examples from a 600-conversation local candidate. No new model has been trained on it. |


## Contents

- [What the Studio can do](#unified-studio)
- [Training and scores](#training-and-evaluation)
- [Model downloads and datasets](#published-artifacts)
- [Demo evidence and sources](#delivery-and-evidence)
- [Local setup and architecture](#run-locally)
- [Development and license](#development)

## Unified Studio

The Studio interface accepts benchmark questions, verified credit lookups, image/clip comparison and optional voice in one conversation. Clip comparison samples frames; it does not listen to the clip or guarantee identity consistency. Frame comparison needs Pillow and a local vision model. Microphone transcription uses `whisper-cli` and the file named by `TUTAR_WHISPER_MODEL`; read-aloud currently uses macOS `say`. These optional components do not affect benchmark lookup.

## Training and evaluation

**New training-data candidate:** the v5 local candidate has **600 conversations**.
The [public synthetic supplement](docs/datasets/tutar-chat-v5/README.md) contains
317 shareable new examples. This is a data release, not a retrained model.
The figures below are from the previous training and application checks.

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

Qwen improved output formatting but selected the right tool and arguments
less often on the Colab split. Llama improved tool selection and argument
accuracy on that split. Qwen stays the default in Studio.

### Separate checks on the released Studio

| Check | Observed result |
|---|---|
| Qwen on 12 new Turkish scenarios, base → LoRA | Correct answers **4/12 → 7/12**; valid JSON **6/12 → 12/12**; exact tool and arguments **5/8 → 4/8** |
| Studio with verified SQLite routing, same 12 scenarios | **12/12** correct answers; **0** unsupported numeric answers |
| Local app regressions | **32** Python tests and **6** clip consistency checks passed |
| Separate Qwen3-VL 2B LoRA experiment | **55/60** state decisions correct; **17/20** synthetic image pairs fully correct |

The 12/12 is an **application** result, not a new score for either text model.
Studio now rejects unsupported model versions and compares like-for-like
metrics. In the local checklist smoke test, Qwen chose the requested category
and difficulty; Llama initially chose the wrong difficulty, and Studio
corrected it using the explicit request. No text model was retrained for
these fixes. The visual experiment measures synthetic frame-pair decisions,
not full video analysis. See the [evaluation notes](docs/evaluation.md).

## Published artifacts

- [Qwen LoRA adapter](https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507)
- [Llama LoRA adapter](https://huggingface.co/Biontra/Llama-3.2-3B-TUTAR)
- [Qwen Q4_K_M GGUF](https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507-GGUF)
- [Sanitized training data, manual access approval](https://huggingface.co/datasets/Biontra/tutar-studio-conversations)
- [Chat v5 synthetic training supplement](docs/datasets/tutar-chat-v5/README.md)

## Delivery and evidence

The [earlier 17-second benchmark comparison](docs/media/studio-demo.mp4) is also available.

The visual-check example uses a cropped excerpt of [Tears of Steel](https://mango.blender.org/about/), directed by Ian Hubert and produced by the Blender Foundation, under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Attribution is also visible in the recording.

- [Data provenance, split and review](docs/data-quality.md)
- [Base vs. fine-tuned evaluation and text-side spot check](docs/evaluation.md)
- [Fine-tune portfolio page](docs/fine-tune.html)

The local delivery directory is `outputs/delivery/`. It holds the two model
cards and adapter packages, a sanitized training release candidate, separately
held-out files, learning curves, and the Studio recording at
`evidence/studio-demo.mp4`. The portfolio page plays the bundled recording. The standalone Qwen GGUF was
also verified in Ollama 0.32.15 on December 4. Studio returned HTTP 200 and
retrieved Wan 3.0’s character retention score of 92.1% (281/305).

## Data sources

- [TUTAR benchmark code and public results](https://github.com/Biontra/character-consistency-bench)
- [Public NEXA question examples](https://github.com/nexa-lab-ai/nexa-bench/blob/main/sorular/Biontra.csv)

The repository excludes raw conversations, training exports, model weights,
and machine-local caches.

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

### Optional runtimes and media tools

If Ollama is unavailable, Studio can optionally talk to a locally managed llama.cpp text-model router bound to `127.0.0.1:8738`. Set `TUTAR_TEXT_RUNTIME=llama-router` and point `TUTAR_TEXT_KEY_FILE` to a private local file containing the router API key. Set `TUTAR_QWEN_MODEL` and `TUTAR_LLAMA_MODEL` to the configured model aliases. Keep the router private and do not commit the key, private data or weights.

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

## Development

Run the local regression tests with `python3 -B -m unittest discover -s tests`.
See the [contributor notes](docs/contributor-notes.md) for filename exceptions,
Git exclusions, and the licensing scope.

## License

The original Studio application source and project-authored tests are licensed under [MIT](LICENSE). Benchmark and training data (including the SQLite database), model weights and adapters, training notebooks, demo media, and third-party materials are not covered by this license. See their respective terms where applicable.
