"""Create a redacted training-only release candidate. Never edit the original split."""
import argparse
import json
from pathlib import Path
import re

from validate_delivery import ROOT, RISK, canonical

REPLACEMENTS = {
    "Kaan’a": "Proje geliştiricisine",
    "portföydeki iletişim adresi adresinden": "portföydeki iletişim adresinden",
    "https://github.com/Biontra/character-consistency-bench/blob/main/results/sonuclar.csv":
        "TUTAR benchmark repository → results/sonuclar.csv",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/hazirlik/train.jsonl")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    lines = []
    changes = []
    for index, line in enumerate(args.source.read_text(encoding="utf-8").splitlines(), 1):
        record = json.loads(line)
        before = canonical(record)
        for message in record["messages"]:
            text = message.get("content")
            if message["role"] not in ("user", "assistant") or not isinstance(text, str):
                continue
            for source, replacement in REPLACEMENTS.items():
                text = text.replace(source, replacement)
            message["content"] = text
        after = canonical(record)
        if before != after:
            changes.append(index)
        matched = [name for name, pattern in RISK.items() if re.search(pattern, after)]
        if matched:
            raise SystemExit(f"Unresolved privacy flag on source row {index}: {', '.join(matched)}")
        lines.append(after)
    if args.source.resolve() == args.output.resolve() or args.output.exists():
        raise SystemExit("Use a new output path to preserve existing snapshots.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(lines), "changed_rows": changes, "privacy_flags": []}))


if __name__ == "__main__":
    main()
