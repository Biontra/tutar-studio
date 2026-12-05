# Run TUTAR Studio locally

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

## What Studio can do

The Studio interface accepts benchmark questions, verified credit lookups, image/clip comparison and optional voice in one conversation. Clip comparison samples frames; it does not listen to the clip or guarantee identity consistency. Frame comparison needs Pillow and a local vision model. Microphone transcription uses `whisper-cli` and the file named by `TUTAR_WHISPER_MODEL`; read-aloud currently uses macOS `say`. These optional components do not affect benchmark lookup.

The [text-only browser demo](https://biontra.github.io/tutar-browser.html) runs Qwen on your device (about 2.5 GB on first load). It does not support voice or media uploads.

## Optional runtimes and media tools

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

## Sources, demo attribution and evidence

- [TUTAR benchmark code and public results](https://github.com/Biontra/character-consistency-bench)
- [Public NEXA question examples](https://github.com/nexa-lab-ai/nexa-bench/blob/main/sorular/Biontra.csv)

The repository excludes raw conversations, training exports, model weights,
and machine-local caches.

The [earlier 17-second benchmark comparison](media/studio-demo.mp4) is also available.

The visual-check example uses a cropped excerpt of [Tears of Steel](https://mango.blender.org/about/), directed by Ian Hubert and produced by the Blender Foundation, under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Attribution is also visible in the recording.

- [Data provenance, split and review](data-quality.md)
- [Base vs. fine-tuned evaluation and text-side spot check](evaluation.md)
- [Fine-tune portfolio page](fine-tune.html)

The local delivery directory is `outputs/delivery/`. It holds the two model
cards and adapter packages, a sanitized training release candidate, separately
held-out files, learning curves, and the Studio recording at
`evidence/studio-demo.mp4`. The portfolio page plays the bundled recording. The standalone Qwen GGUF was
also verified in Ollama 0.32.15 on December 4. Studio returned HTTP 200 and
retrieved Wan 3.0’s character retention score of 92.1% (281/305).

## Regression tests

Run `python3 -B -m unittest discover -s tests`. See the [contributor notes](contributor-notes.md) for filename exceptions, Git exclusions, and the licensing scope.
