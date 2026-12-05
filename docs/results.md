# Training and evaluation results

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

**Separate checks on the released Studio**

| Check | Observed result |
|---|---|
| Qwen on 12 new Turkish scenarios, base → LoRA | Correct answers **4/12 → 7/12**; valid JSON **6/12 → 12/12**; exact tool and arguments **5/8 → 4/8** |
| Studio with verified SQLite routing, same 12 scenarios | **12/12** correct answers; **0** unsupported numeric answers |
| Local app regressions | **51** Python tests (re-run on 5 December 2026) and **6** clip consistency checks passed |
| Separate Qwen3-VL 2B LoRA experiment | **55/60** state decisions correct; **17/20** synthetic image pairs fully correct |

The 12/12 is an **application** result, not a new score for either text model.
Studio now rejects unsupported model versions and compares like-for-like
metrics. In the local checklist smoke test, Qwen chose the requested category
and difficulty; Llama initially chose the wrong difficulty, and Studio
corrected it using the explicit request. No text model was retrained for
these fixes. The visual experiment measures synthetic frame-pair decisions,
not full video analysis. See the [evaluation notes](evaluation.md).

## Model downloads and training data

- [Qwen LoRA adapter](https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507)
- [Llama LoRA adapter](https://huggingface.co/Biontra/Llama-3.2-3B-TUTAR)
- [Qwen Q4_K_M GGUF](https://huggingface.co/Biontra/TUTAR-Qwen3-4B-Instruct-2507-GGUF)
- [Sanitized training data, manual access approval](https://huggingface.co/datasets/Biontra/tutar-studio-conversations)
- [Chat v5 synthetic training supplement](datasets/tutar-chat-v5/README.md)
