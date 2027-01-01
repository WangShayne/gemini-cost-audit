#!/usr/bin/env python3
"""Audit LLM API spend after a price change and suggest downgrade routes.

Reads a usage export (CSV or JSON) and an editable price table you fill in
from the provider's official pricing page. It never hard-codes provider
prices: the bundled sample table is clearly marked EXAMPLE.

Usage rows: model, task_type, requests, input_tokens, output_tokens,
optional cached_input_tokens, quality_sensitive (true/false).

Price table (JSON):
{
  "currency": "USD",
  "note": "EXAMPLE ...",
  "models": {
    "model-a": {"old": {"input_per_1m": 0.30, "output_per_1m": 2.50,
                        "cached_input_per_1m": 0.075},
                "new": {"input_per_1m": 0.60, "output_per_1m": 5.00,
                        "cached_input_per_1m": 0.15},
                "tier": 2},
    "model-lite": {"old": {...}, "new": {...}, "tier": 1}
  }
}
Lower tier = cheaper / less capable. Downgrade = move a row to the highest
tier still below its current model, when the task looks safe to downgrade.
"""
import argparse, csv, json, sys
from pathlib import Path

# Task types that usually tolerate a cheaper model. Anything else, or any
# row flagged quality_sensitive, is kept on its current model.
DOWNGRADE_OK = {"classification", "extraction", "tagging", "routing",
                "summarization_short", "translation_short", "embedding_text"}
KEEP_TASKS = {"code_generation", "reasoning", "agent_planning",
              "legal", "medical", "financial_advice"}


def load_usage(path):
    text = Path(path).read_text(encoding="utf-8")
    if path.endswith(".json"):
        rows = json.loads(text)
    else:
        rows = list(csv.DictReader(text.splitlines()))
    out = []
    for r in rows:
        out.append({
            "model": str(r["model"]).strip(),
            "task_type": str(r.get("task_type", "unknown")).strip().lower(),
            "requests": int(float(r.get("requests", 0))),
            "input_tokens": int(float(r["input_tokens"])),
            "output_tokens": int(float(r["output_tokens"])),
            "cached_input_tokens": int(float(r.get("cached_input_tokens", 0) or 0)),
            "thinking_tokens": int(float(r.get("thinking_tokens", 0) or 0)),
            "quality_sensitive": str(r.get("quality_sensitive", "")).strip().lower()
                                 in ("true", "1", "yes"),
        })
    if not out:
        raise ValueError("usage file has no rows")
    return out


def row_cost(row, price):
    fresh = max(row["input_tokens"] - row["cached_input_tokens"], 0)
    cached_rate = price.get("cached_input_per_1m", price["input_per_1m"])
    return (fresh / 1e6 * price["input_per_1m"]
            + row["cached_input_tokens"] / 1e6 * cached_rate
            + (row["output_tokens"] + row.get("thinking_tokens", 0))
            / 1e6 * price["output_per_1m"])  # thinking bills as output


def downgrade_target(row, models):
    """Return (target_model, reason) or (None, reason_to_keep)."""
    if row.get("thinking_tokens", 0) > 0:
        return None, "row uses thinking tokens; cheaper tier may not match reasoning quality"
    if row["quality_sensitive"]:
        return None, "flagged quality_sensitive"
    if row["task_type"] in KEEP_TASKS:
        return None, f"task_type {row['task_type']} is quality-critical"
    if row["task_type"] not in DOWNGRADE_OK:
        return None, f"task_type {row['task_type']} not in downgrade-safe list"
    cur_tier = models[row["model"]].get("tier", 99)
    cands = [(m.get("tier", 99), name) for name, m in models.items()
             if m.get("tier", 99) < cur_tier]
    if not cands:
        return None, "already on the cheapest tier in the table"
    return max(cands)[1], f"{row['task_type']} usually tolerates a cheaper tier"


def audit(usage, table):
    models = table["models"]
    missing = sorted({r["model"] for r in usage} - set(models))
    if missing:
        raise ValueError(f"models missing from price table: {missing}")
    rows, tot_old, tot_new, tot_routed = [], 0.0, 0.0, 0.0
    for r in usage:
        old = row_cost(r, models[r["model"]]["old"])
        new = row_cost(r, models[r["model"]]["new"])
        target, reason = downgrade_target(r, models)
        routed = row_cost(r, models[target]["new"]) if target else new
        # A downgrade that does not actually save money is not a downgrade.
        if target and routed >= new:
            target, reason, routed = None, "cheaper tier is not cheaper at new prices", new
        tot_old += old; tot_new += new; tot_routed += routed
        rows.append({**r, "cost_old": round(old, 4), "cost_new": round(new, 4),
                     "downgrade_to": target, "reason": reason,
                     "cost_routed": round(routed, 4),
                     "saving": round(new - routed, 4),
                     "confidence": "medium" if target else "high"})
    rows.sort(key=lambda x: -x["saving"])
    return {"currency": table.get("currency", "USD"),
            "price_table_note": table.get("note", ""),
            "total_old": round(tot_old, 2), "total_new": round(tot_new, 2),
            "total_routed": round(tot_routed, 2),
            "increase_pct": round((tot_new / tot_old - 1) * 100, 1) if tot_old else None,
            "saving_vs_new": round(tot_new - tot_routed, 2),
            "saving_pct": round((1 - tot_routed / tot_new) * 100, 1) if tot_new else None,
            "rows": rows}


def render_md(rep):
    c = rep["currency"]
    lines = ["# API cost audit", "",
             f"Price table note: {rep['price_table_note'] or '(none)'}", "",
             f"- Cost at old prices: **{rep['total_old']} {c}**",
             f"- Cost at new prices, no changes: **{rep['total_new']} {c}** "
             f"({rep['increase_pct']:+}% vs old)",
             f"- Cost after suggested downgrades: **{rep['total_routed']} {c}** "
             f"(saves {rep['saving_vs_new']} {c}, {rep['saving_pct']}%)", "",
             "| model | task | requests | old | new | downgrade to | routed | saving | why |",
             "|---|---|---:|---:|---:|---|---:|---:|---|"]
    for r in rep["rows"]:
        lines.append(f"| {r['model']} | {r['task_type']} | {r['requests']} | "
                     f"{r['cost_old']} | {r['cost_new']} | {r['downgrade_to'] or '—'} | "
                     f"{r['cost_routed']} | {r['saving']} | {r['reason']} |")
    lines += ["", "## Before you route anything",
              "- Prices come from YOUR price table. Re-check them against the "
              "provider's official pricing page; this tool invents no prices.",
              "- A downgrade suggestion is a cost statement, not a quality "
              "guarantee. Shadow-test the cheaper tier on real traffic first.",
              "- Downgrade savings are medium-confidence estimates until "
              "shadow-tested; kept rows are high-confidence (no change).",
              "- Cached-token savings assume your cache hit rate stays the same "
              "after routing; measure it again after the change."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--usage", required=True)
    p.add_argument("--prices", required=True)
    p.add_argument("--out-md"), p.add_argument("--out-json")
    a = p.parse_args(argv)
    try:
        rep = audit(load_usage(a.usage),
                    json.loads(Path(a.prices).read_text(encoding="utf-8")))
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr); return 1
    md = render_md(rep)
    if a.out_md: Path(a.out_md).write_text(md, encoding="utf-8")
    if a.out_json: Path(a.out_json).write_text(
        json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"old {rep['total_old']} -> new {rep['total_new']} {rep['currency']} "
          f"({rep['increase_pct']:+}%), routed {rep['total_routed']} "
          f"(saves {rep['saving_pct']}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
