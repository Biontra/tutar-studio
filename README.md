<h1 align="center">TUTAR Studio</h1>

<h3 align="center">Ask which video model keeps a character consistent. Answers come from measured data, not guesses.</h3>

<p align="center">
  <a href="https://biontra.github.io/tutar-browser.html"><img src="https://img.shields.io/badge/Try%20it-in%20your%20browser-b5372b?style=for-the-badge" alt="Try the text-only demo in your browser"></a>
  <a href="https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507"><img src="https://img.shields.io/badge/Models-Hugging%20Face-444c56?style=for-the-badge&logo=huggingface" alt="Models on Hugging Face"></a>
</p>

<p align="center">
  <img src="docs/media/studio-demo.gif" alt="TUTAR Studio: a checklist item is fetched, a credit question is answered from published prices, then a reference image and a clip are compared frame by frame for hair, clothing and accessories" width="820">
</p>

<table align="center">
  <tr>
    <td align="center" valign="top" width="200"><h1>12/12</h1><b>Studio answers right</b><br><sub>12 new Turkish questions, verified SQLite lookup, 0 made-up numbers</sub></td>
    <td align="center" valign="top" width="200"><h1>13 → 1</h1><b>Format errors</b><br><sub>Qwen 4B before and after fine-tuning, 42 held-out turns</sub></td>
    <td align="center" valign="top" width="200"><h1>2</h1><b>Fine-tuned models</b><br><sub>Qwen 3 4B and Llama 3.2 3B LoRA adapters, both published</sub></td>
    <td align="center" valign="top" width="200"><h1>51</h1><b>Tests</b><br><sub>local regression tests, all passing</sub></td>
  </tr>
</table>

## What it does

- **Benchmark answers:** ask about a model's character consistency or prompt following; the number comes from the TUTAR benchmark database, never from the language model.
- **Clip check:** upload a reference image and a clip; Studio samples frames and compares hair, clothing and accessories. It does not listen to audio or promise full identity checks.
- **Credit lookup:** published example credit costs for matching duration, resolution and model version. It never starts a generation.
- **Voice (optional):** speak your question, hear the answer.

**Try asking:** “Wan 3.0’ın TUTAR’da genel karakteri koruma oranı kaç?” The answer is **92.1%**, read from the bundled data. The interface is in Turkish.

## Honest results

Fine-tuning helped formatting more than tool choice. Qwen made fewer format errors (13 → 1) but picked the right tool less often (9/12 → 6/12); Llama picked the right tool more often (0/12 → 4/12). That is why Studio checks every number against the database itself. The 12/12 is an **application** result, not a model score.

Full tables, test limits and downloads: [`docs/results.md`](docs/results.md).

## Run locally

Needs Python 3.10+ and [Ollama](https://ollama.com).

```bash
ollama pull qwen3:4b-instruct
TUTAR_QWEN_MODEL=qwen3:4b-instruct TUTAR_PORT=8732 python3 studio/studio.py
```

Then open http://127.0.0.1:8732/. That runs the base model; to use the fine-tuned adapter, optional runtimes and the architecture, see [`docs/run-locally.md`](docs/run-locally.md).

## License

The Studio application source and project-authored tests are [MIT](LICENSE). Benchmark and training data (including the SQLite database), model weights and adapters, training notebooks, demo media and third-party materials are not covered by this license.

The demo uses a cropped excerpt of [Tears of Steel](https://mango.blender.org/about/) (Ian Hubert / Blender Foundation, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)). Sources and evidence: [`docs/run-locally.md`](docs/run-locally.md#sources-demo-attribution-and-evidence).
