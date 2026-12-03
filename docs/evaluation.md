# Base and fine-tuned evaluation

Both Colab runs used Tesla T4, Unsloth and 4-bit QLoRA. The runs used the same 265 train conversations and 29 held-out human-labelled conversations. Tool and format metrics use the same 42 held-out assistant turns and deterministic 160-token generation. Twelve turns required tools. An exact argument success requires the correct tool and matching arguments.

| Model | Tool selection / 12 | Tool and arguments / 12 | Format errors / 42 | Unnecessary calls |
|---|---:|---:|---:|---:|
| Qwen3 4B Instruct 2507 base | 9 (75.0%) | 7 (58.3%) | 13 | 3 |
| Qwen3 4B Instruct 2507 + LoRA | 6 (50.0%) | 5 (41.7%) | 1 | 1 |
| Llama 3.2 3B Instruct base | 0 (0.0%) | 0 (0.0%) | 4 | 1 |
| Llama 3.2 3B Instruct + LoRA | 4 (33.3%) | 4 (33.3%) | 3 | 2 |

Qwen improved output format while losing tool-selection and argument accuracy on this split. Llama improved tool-selection and matched arguments, with one extra unnecessary call. These results do not isolate the effect of training data, prompt format or model family.

Both runs used LoRA rank 16, alpha 16, learning rate 0.0002, two epochs, length 2048, batch size 1, gradient accumulation 8 and seed 42. Reported training time was 1,114 seconds for Qwen and 761 seconds for Llama. The archived loss plots and reports accompany the delivery pack.

## Text-side benchmark spot check

Seven archived held-out turns cover frame comparison, action vs. identity, step order, occlusion, another frame comparison, an English distinction, and an English description of TUTAR. This post-hoc manual spot check awards one point for each criterion demonstrated, up to two per turn. The prompts and exact references remain held out. Cases shown below are criteria summaries, independent of the archived wording.

| Criteria | Qwen base | Qwen LoRA | Llama base | Llama LoRA |
|---|---:|---:|---:|---:|
| Compare clear frames from both clips; name physical identity cues | 1 | 0 | 0 | 0 |
| Identify successful action vs. lost identity; avoid unsupported numeric scoring | 0 | 1 | 0 | 1 |
| Preserve action order; mention continuity checks across the clip | 0 | 1 | 1 | 1 |
| Check neighboring frames; mark obscured details as unobservable without deducting points | 0 | 0 | 0 | 0 |
| Select clear frames from both clips; name facial or hair cues | 0 | 0 | 0 | 0 |
| Explain prompt following in English; explain character consistency in English | 2 | 2 | 0 | 0 |
| Explain reference-image fidelity in English; explain prompt adherence in English | 0 | 1 | 0 | 0 |
| Total, out of 14 criteria | **3** | **5** | **1** | **2** |

In the occlusion case all four conditions missed both criteria. The sample is small and post-hoc. It is a text-side score and does not measure whether either model can analyze video.

## Studio smoke test

The same five live application cases were exercised against both registered adapters. Each model passed the three score/leader queries with the requested tool, arguments and results. Qwen avoided calling tools on both private/unmeasured requests. Llama attempted two invalid lookups, without returning private content or inventing a score. Qwen remains the default in Studio. That local smoke test uses Ollama and application validation, separately from the Colab evaluation above.
