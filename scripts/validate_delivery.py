"""Audit the existing split, review ledger and candidate data without printing raw PII."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio"))
from araclar import TANIMLAR, arguman_kontrol

RISK = {
    "email": r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
    "phone_or_id": r"(?<!\w)(?:\+?90[ .-]?)?(?:\(?0?5\d{2}\)?[ .-]?)\d{3}[ .-]?\d{2}[ .-]?\d{2}(?!\w)|(?<!\w)\d{11}(?!\w)",
    "credential": r"(?i)(?:hf_[a-z0-9]{20,}|(?:ghp|gho)_[a-z0-9]{25,}|sk-[a-z0-9_-]{20,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----|(?:token|api[_ -]?key|password)\s*[:=]\s*[\w-]{12,})",
    "private_path_or_tunnel": r"(?i)/(?:Users|home|Volumes)/[^\s/]+|https?://[^\s/]*(?:ngrok|trycloudflare)\.[^\s/]+",
    "private_cloud_link": r"(?i)https?://(?:drive|docs|colab\.research)\.google\.com/[^\s]+",
    "social_identifier": r"(?i)(?:github\.com|huggingface\.co)/Biontra|\bKaan\b",
}
MOJIBAKE = re.compile(r"\ufffd|Ã[\x80-\xbf]|Ä[±°Ÿž]|Å[Ÿž]|â[€™œž]")


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load(path, errors):
    rows = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = json.loads(line)
            if not isinstance(row, dict) or not isinstance(row.get("messages"), list):
                raise ValueError
        except ValueError:
            errors.append([path.name, i, "invalid JSON or conversation"])
            continue
        rows.append(row)
    return rows


def user_key(row):
    return tuple(" ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", m["content"]).casefold()))
                 for m in row["messages"] if m["role"] == "user")


def audit(args):
    errors, risks = [], []
    datasets = {n: load(args.source / f"{n}.jsonl", errors)
                for n in ("sohbetler", "train", "test", "insan_yedek")}
    train, test = datasets["train"], datasets["test"]
    if list(map(canonical, datasets["sohbetler"])) != list(map(canonical, train + test)):
        errors.append(["sohbetler", "train/test concatenation differs"])
    for name in ("sohbetler", "train", "test"):
        seen = set()
        for i, row in enumerate(datasets[name], 1):
            messages = row["messages"]
            if not messages or messages[0].get("role") != "system" or not any(m.get("role") == "user" for m in messages):
                errors.append([name, i, "invalid message roles"])
            key = user_key(row)
            if key in seen:
                errors.append([name, i, "normalized duplicate user exchange"])
            seen.add(key)
            declared = {item["function"]["name"]: item["function"]["parameters"] for item in row["tools"]}
            pending = []
            for m in messages:
                if m.get("role") == "assistant" and m.get("tool_calls"):
                    for call in m["tool_calls"]:
                        fn = call["function"]
                        tool, params = fn["name"], fn["arguments"]
                        if tool not in declared or declared[tool] != TANIMLAR.get(tool) or arguman_kontrol(tool, params):
                            errors.append([name, i, "unknown tool or invalid arguments"])
                        pending.append(tool)
                if m.get("role") == "tool":
                    if not pending or pending.pop(0) != m.get("name"):
                        errors.append([name, i, "unmatched tool response"])
                    try:
                        json.loads(m["content"])
                    except (ValueError, TypeError):
                        errors.append([name, i, "tool response is not JSON"])
            if pending:
                errors.append([name, i, "missing tool response"])
            raw = canonical(row)
            if MOJIBAKE.search(raw):
                errors.append([name, i, "Turkish encoding artifact"])
            if name in ("train", "test"):
                for label, pattern in RISK.items():
                    if re.search(pattern, raw):
                        risks.append([name, i, label])
    overlap = len({user_key(row) for row in train} & {user_key(row) for row in test})
    if overlap:
        errors.append(["split", overlap, "normalized user exchanges overlap"])
    if any(row["kaynak"] != "insan" for row in test):
        errors.append(["test", "holdout contains non-human records"])
    ledger = args.source / "sentetik_inceleme.csv"
    review = Counter()
    reviewed_lines = set()
    with ledger.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            line = int(record["egitim_satiri"])
            outcome = record["durum (ok / duzeltildi / sil)"].strip()
            review[outcome] += 1
            if not 1 <= line <= len(train) or line in reviewed_lines:
                errors.append(["review", line, "invalid or duplicate training reference"])
                continue
            reviewed_lines.add(line)
            row = train[line - 1]
            fields = {"kullanici": "user", "asistan": "assistant", "arac_yanitlari": "tool"}
            if row["kaynak"] != "ai" or outcome not in ("ok", "duzeltildi", "sil"):
                errors.append(["review", line, "invalid source or status"])
            if outcome != row["kontrol"]:
                errors.append(["review", line, "status differs from training export"])
            for key, role in fields.items():
                value = "\n".join(m["content"] for m in row["messages"] if m["role"] == role and m.get("content"))
                if value != record[key]:
                    errors.append(["review", line, f"{key} differs from training export"])
    raw_human = (args.source.parent / "human_dialogues.txt").read_text(encoding="utf-8")
    human_blocks = [
        tuple(text.strip() for text in re.findall(r"(?m)^KULLANICI:[ \t]*(.+)$", block))
        for block in re.split(r"(?m)^### SOHBET[ \t]*$", raw_human)
        if block.strip()
    ]
    human_export = [
        tuple(m["content"].strip() for m in row["messages"] if m["role"] == "user")
        for row in datasets["sohbetler"] + datasets["insan_yedek"] if row["kaynak"] == "insan"
    ]
    if Counter(human_export) != Counter(human_blocks):
        errors.append(["human source", "exported user turns do not match recorded dialogue blocks"])
    summary = {
        "records": {name: {"count": len(rows), "origin": dict(Counter(row["kaynak"] for row in rows)),
                           "tool_conversations": sum(any(m.get("tool_calls") for m in row["messages"]) for row in rows)}
                    for name, rows in datasets.items()},
        "sha256": {name: hashlib.sha256((args.source / f"{name}.jsonl").read_bytes()).hexdigest() for name in datasets},
        "human_source_blocks": len(human_blocks),
        "human_blocks_matching_export": sum((Counter(human_export) & Counter(human_blocks)).values()),
        "normalized_train_test_overlap": overlap,
        "review": dict(review),
        "errors": errors,
        "privacy_candidates": risks,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/hazirlik")
    raise SystemExit(audit(parser.parse_args()))
