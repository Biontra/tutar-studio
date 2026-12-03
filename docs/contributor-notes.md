# Contributor notes

New developer documents and standalone commands use English, lower-case
kebab-case names. Python module imports and unittest discovery use Python names.
Studio's interface, model prompts, public examples, dataset fields, tool names,
and SQLite schema use the benchmark's Turkish terminology.

## Established paths

| Path | Purpose |
|---|---|
| `studio/start-studio.command` | English macOS launcher name. `studio/Baslat.command` forwards to it. |
| `scripts/prepare-dataset.py` | English dataset preparation command. `scripts/prepare_dataset.py` forwards to it. |
| `scripts/validate_delivery.py`, `tests/test_higgsfield_models.py` | Importable Python audit module and unittest discovery filename. |
| `TUTAR_Colab.ipynb`, `TUTAR_Llama.ipynb` | Published notebook paths and existing Colab references. |
| `studio/araclar.py`, `studio/araclar.json`, `studio/veri/tutar.db` | Existing tool module and resource paths. The SQL schema and tool contract also use Turkish names. |
| `README.md`, `.gitignore` | Standard repository filenames. |
| `NOTLAR.md`, `data/`, `outputs/` | Local notes, datasets and delivery evidence. Existing download paths and formats remain in use. |

Git ignores the local notes, raw dataset, delivery outputs, model weights,
environment files, caches and notebook checkpoints. The public SQLite snapshot
and the demo MP4 are deliberate tracked assets. Review the staged file list
before a future release.

## Proposed licensing scope

For the original Studio source, contributor-written scripts, notebook
contributions and developer prose, MIT is a compact permissive option.
Apache 2.0 is another permissive option with an express patent grant and
additional notice terms. Both require a project owner decision. This note
does not grant a license.

Use an explicit file-level scope if a license is selected. Review third-party
notebook snippets, the bundled SQLite benchmark results and public examples,
and rights to any recorded media independently. Public availability does
not establish redistribution or relicensing rights.

Model artifacts have separate terms. The Qwen base is Apache 2.0. The Llama
adapter package carries the Llama 3.2 Community License and its notice.
The manually gated training dataset has a separate card and access conditions.
Gating is an access policy. It does not itself grant a data license.

- [MIT license text](https://choosealicense.com/licenses/mit/)
- [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)
- [Llama 3.2 Community License](https://www.llama.com/llama3_2/license/)
