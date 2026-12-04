# Training data and quality audit

The original training snapshot contains 294 conversations: 40 marked human and 254 marked synthetic. The source file has 56 human-led dialogue blocks. The preparation code selected 40 and left 16 in reserve. The source labels describe how the rows were recorded. Human-led examples were formatted and some tool outputs were attached during preparation. The files alone cannot establish that every phrase in the 40 human-labelled examples was written entirely without AI assistance.

| Snapshot | Human | Synthetic | Total | With tool calls |
|---|---:|---:|---:|---:|
| Combined | 40 | 254 | 294 | 224 (76.2%) |
| Train | 11 | 254 | 265 | 213 (80.4%) |
| Held out | 29 | 0 | 29 | 11 (37.9%) |
| Human reserve outside the dataset | 16 | 0 | 16 | 6 |

The split is 90.14% train and 9.86% held out. Normalized user exchanges had zero exact duplicates and zero overlap across train and held out. This check does not measure semantic overlap. Repeated synthetic template families and public tool results are shared by design.

The synthetic source contains four pre-existing JSONL rows and 250 expanded cases. The local generation code defines Turkish prompts for individual metric lookup, two-model comparisons, public control examples and original scene guidance. Benchmark numbers and public examples were filled from the source data and validated tools. Codex assisted that scripted expansion. An exact model identifier and prompt for the four pre-existing rows were not recorded in the available source, so they cannot be attributed to a verified standalone generation run.

The review ledger has 51 unique synthetic rows (20.08%). All 51 are marked `ok`; zero corrections and zero deletions were logged. The ledger does not record three observed error categories. The automated checks separately cover JSON and tool response order, tool schema and arguments, duplicate prompts and split overlap, and Turkish text encoding. No failures were found in those checks.

Run the audit from the project root:

```sh
python3 -B scripts/validate_delivery.py
python3 -B scripts/prepare-dataset.py --output /path/to/new/train.jsonl
```

The source audit identified two author references in the original train file and five in the private holdout. The training-only release candidate generalizes the two train references and passed regex checks for email, telephone/ID patterns, credentials, private links and known author identifiers. The raw human source, combined file, review ledger, held-out prompts and per-turn predictions are excluded from the release candidate. Pattern scanning cannot establish the absence of every possible identifier or the rights status of all material.

The exact training and holdout snapshots remain local. The sanitized publication candidate differs from the historical training snapshot in two rows and has not been used for retraining.

## Chat v5: new training-data candidate

The local v5 candidate combines the original 265 training conversations with
335 new synthetic conversations, for 600 total. The published
[317-row synthetic supplement](datasets/tutar-chat-v5/README.md) excludes 18
rows with question-set excerpts, the original training snapshot, and both
holdouts (29 original human conversations and 55 synthetic conversational tests).
No adapter was retrained on v5. Historical scores in the README and evaluation
notes are unchanged.
