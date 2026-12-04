# TUTAR chat v5: public synthetic supplement

[Download the JSONL](synthetic-train.jsonl) · [Back to TUTAR Studio](../../../README.md)

This training-only supplement publishes **317 synthetic conversations** from the
**600-conversation local training candidate**. It has not been used to retrain
the published Qwen or Llama adapters. The live demo and reported scores are unchanged.

| Set | Conversations | Availability |
|---|---:|---|
| Original training snapshot | 265 | Not included here |
| New synthetic supplement, all local rows | 335 | 317 public, 18 withheld |
| Combined training candidate | 600 | Local working copy |
| Original human holdout | 29 | Withheld |
| Synthetic conversational holdout | 55 | Withheld |

The 317 public rows include **146 conversations with tool calls** and
**109 multi-turn conversations**. They cover assistant identity,
project purpose, follow-up context, selected model metadata, off-topic questions,
clarification, and benchmark tool routing. Tool outputs come from the published
TUTAR benchmark's aggregate measurements; many measurement examples use
systematic templates. The 18 withheld conversations include verbatim public
question-set excerpts that were not cleared for redistribution in this dataset.

Each line has `messages`, `tools`, `kaynak`, and `kontrol`. The new
rows are synthetic (`kaynak: ai`), not human evidence. This file is an
add-on, not a replacement for the original training snapshot. Keep held-out
prompts separate, and evaluate the two adapters with the app's answer rules
both enabled and disabled before reporting any new gain.

Sources: [TUTAR benchmark](https://github.com/Biontra/character-consistency-bench)
and [data-quality notes](../../data-quality.md). The repository's MIT
license covers the specified source code and tests, not this dataset or third-party content.

SHA-256 (`synthetic-train.jsonl`): `b8c3d8548e356104a769cae720e723e284e1051ab09d03286d4c92daec4e0c89`
