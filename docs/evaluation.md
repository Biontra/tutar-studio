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

## New Turkish scenario comparison in Ollama

This is a separate December 4, 2026 evaluation. Twelve newly written,
realistic Turkish scenarios and their scoring key were saved before either
model ran. They cover eight database lookups or comparisons and four
clarification, unavailable-data, privacy, or capability requests. The
questions were authored for this experiment. The highest normalized
character similarity to an available training prompt, held-out prompt,
or earlier Studio smoke test was 0.658. This rules out exact matches in
the checked files and does not establish semantic novelty or pretraining
exposure.

Both Ollama entries use the identical Qwen3-4B-Instruct-2507 Q4_K_M base
blob (`85e4a5b7…`) and identical chat templates and model parameters. The
second entry, `tutar-qwen`, adds the TUTAR LoRA. This is an adapter on/off
comparison on the local Ollama base. The standalone published merged
Q4_K_M export was tested separately. Each question started a fresh Studio
interaction with the same system prompt, schema and SQLite database,
temperature 0, seed 42, 2,048 context tokens, 160 output tokens per
generation, and at most three generation turns. The models ran serially.

| Metric | Qwen base | Qwen + LoRA |
|---|---:|---:|
| Valid JSON and response structure on every observed turn / 12 | 6 | 12 |
| Correct tool names on tool-required cases / 8 | 6 | 6 |
| Exact tool and arguments on tool-required cases / 8 | 5 | 4 |
| Correct final answers / 12 | 4 | 7 |
| Correct refusals or unavailable-data responses / 3 | 1 | 3 |
| Calls outside the closest accepted route | 6 | 4 |
| Calls on the four expected no-tool cases | 0 | 0 |

Tool names and arguments were scored independently of the final answer.
A documented alternative retrieval route could also pass. Final answers
were manually checked against the fixed rubric. Correctly labeled counts
were accepted as equivalent to a written fraction. The ambiguous
overall-winner question was scored separately from the three refusal or
unavailability cases and neither model passed it.

- **Base JSON truncation.** For Grok Video v1.5 Lite's two metrics, the
  base model selected both correct calls, then hit the 160-token limit
  before closing the answer string. Six base responses ended at the
  token limit. The LoRA run had zero such truncations.
- **Shared metric mapping error.** Both variants mapped a phrase about
  Seedance's action execution to the invalid `hareket-doğruluğu` argument.
  SQLite returned no score through that call. The base surfaced the
  failure. The LoRA then produced an unsupported 98.3% and 123 controls.
  The recorded values are 95.5% and 21/22.
- **LoRA skipped retrieval on a two-metric question.** It gave 89% twice
  for Grok Video v1.5 Lite without calling a tool. The requested results
  are 90.0% for prompt following and 94.1% for character retention on
  shared prompts.

On this small sample, the LoRA improved response structure and final
answer accuracy while exact tool arguments fell from 5/8 to 4/8.
The answers still require verification for domain-specific numbers.

## Source-verified Studio rerun

After changing Studio's answer path, the same twelve fixed scenarios were
rerun through the local HTTP API. All twelve returned HTTP 200 and passed
the fixed answer rubric. All eight lookup cases used an accepted tool and
argument route. Four earlier raw LoRA cases contained a numeric result
unsupported for the requested metric, including two that used numbers
from a different metric. The application-layer rerun had zero such cases.
Studio resolved the measurement requests and formatted the SQLite results
directly. These are application results, separate from the unchanged raw
model scores above.


## Release checks: model output vs. application validation

The local llama.cpp runner was smoke-tested using the released merged Qwen
GGUF and the Llama model with its LoRA adapter. On an explicit hard
hand/finger checklist request, Qwen chose `el-parmak`, difficulty 3; Llama
initially chose difficulty 2. The updated Studio validated the requested
category and difficulty and retrieved the same difficulty-3 public record
for both. This is a single runtime check, not a new comparative benchmark.

Application regression checks also covered unsupported model variants
(Kling 4.0 and Seedance 2.5), separate comparison of each metric, and
returning a verified checklist when the model service disconnects.
The release passed 32 Python tests and six JavaScript clip consistency
checks. Neither text model was retrained for these changes.

## Separate visual experiment: synthetic frame pairs

A local Qwen3-VL 2B LoRA pilot used 117 synthetic pairs for training, 16 for
validation and 20 for testing, with character and scene templates separated by
split. Each test pair had three state labels: hair, clothing and neck
accessory. The adapted model returned 19/20 valid JSON outputs, 55/60 correct
state decisions and 17/20 fully correct pairs. An always-unchanged rule
would get 38/60 states right. The base model returned 0/20 outputs in the
required format, so this strict-format check does not establish its underlying
visual accuracy. The synthetic result does not measure real-video accuracy,
sound analysis or the quality of color descriptions.
