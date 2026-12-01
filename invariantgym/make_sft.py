"""Build an SFT set from teacher episodes recorded with `eval_openai --save-messages`.

python -m invariantgym.make_sft --runs data/teach/*.jsonl --out data/sft --min-kill 0.8

Keeps only episodes whose final suite passed on the original contract and killed at least
--min-kill of the graded mutants. Multi-turn episodes are kept whole, so the student also
learns to read compiler/test feedback and repair. Per target, at most --per-target episodes
(best reward first) so easy families do not dominate. Held-out families are refused.
"""

from __future__ import annotations

import argparse
import glob
import json
import random
from collections import defaultdict
from pathlib import Path

HELDOUT_FAMILIES = {"escrow_fsm", "tally_vote", "interval_map", "fixed_point"}


def family_of(target_id: str) -> str:
    if target_id.startswith("gen_"):
        return target_id[4:].rsplit("_", 2)[0]
    return target_id


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", default="data/sft")
    ap.add_argument("--min-kill", type=float, default=0.8)
    ap.add_argument("--per-target", type=int, default=2)
    ap.add_argument("--val-frac", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    by_target: dict[str, list[dict]] = defaultdict(list)
    seen = kept = 0
    for pat in a.runs:
        for f in glob.glob(pat):
            for line in open(f):
                r = json.loads(line)
                seen += 1
                fam = family_of(r["target_id"])
                if fam in HELDOUT_FAMILIES:
                    raise SystemExit(f"held-out family in teacher data: {r['target_id']}")
                if not r.get("messages") or not r["passed"] or r["kill_rate"] < a.min_kill:
                    continue
                if any(m["role"] == "assistant" and not m["content"].strip() for m in r["messages"]):
                    continue  # reasoning ran out of tokens on some turn; never teach an empty reply
                by_target[r["target_id"]].append(r)

    rows = []
    for tid, eps in by_target.items():
        eps.sort(key=lambda r: (-r["kill_rate"], len(r["stages"])))
        for r in eps[: a.per_target]:
            rows.append({"target_id": tid, "family": family_of(tid), "teacher": r["model"],
                         "turns": len(r["stages"]), "kill_rate": round(r["kill_rate"], 4),
                         "messages": r["messages"]})
            kept += 1

    rng = random.Random(a.seed)
    tids = sorted(by_target)
    rng.shuffle(tids)
    val_t = set(tids[: max(1, int(len(tids) * a.val_frac))]) if len(tids) > 10 else set()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w") as tr, (out / "val.jsonl").open("w") as va:
        for r in rows:
            (va if r["target_id"] in val_t else tr).write(json.dumps(r) + "\n")
    fams = defaultdict(int)
    for r in rows:
        fams[r["family"]] += 1
    stats = {"episodes_seen": seen, "kept": kept, "targets": len(by_target), "val_targets": len(val_t),
             "multi_turn": sum(r["turns"] > 1 for r in rows), "per_family": dict(sorted(fams.items())),
             "teachers": sorted({r["teacher"] for r in rows})}
    (out / "stats.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
