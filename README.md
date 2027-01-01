# API Cost Audit & Downgrade Router

[English](README.md) | [中文](README.zh-CN.md)

**Your model API price just changed — see exactly what it costs you, and which traffic can safely move to a cheaper tier.**

![Overview](docs/overview.png)

```mermaid
flowchart LR
  A[usage export CSV/JSON] --> C[audit]
  B[your price table old vs new] --> C
  C --> D[report: increase % + downgrade routes + saving %]
```

## Quick start

```bash
python3 cost_audit.py --usage sample/usage.csv \
  --prices sample/prices.example.json --out-md report.md
# old 257.45 -> new 407.25 USD (+58.2%), routed 285.45 (saves 29.9%)
```

The sample price table is **invented example data** — copy real prices from
your provider's official pricing page into your own table first.

## How routing decisions work

| Situation | Decision |
|---|---|
| classification / extraction / tagging / routing / short summarization | suggest cheaper tier |
| code generation / reasoning / agent planning / legal / medical / financial | keep current model |
| row flagged `quality_sensitive` | keep, always |
| unknown task type | keep (not on the safe list) |
| cheaper tier not actually cheaper at new prices | keep, and say why |

## Honest limits

- Prices come from **your** table; this tool invents no provider prices and
  cannot know if your table is stale. Re-check before deciding.
- A downgrade suggestion is a cost statement, not a quality guarantee.
  Shadow-test the cheaper tier on real traffic before routing production.
- Cached-token savings assume the cache hit rate survives routing; measure
  it again after the change.

Python 3 stdlib only, runs locally, uploads nothing.
Tests: `python3 -m unittest discover -s tests` (8 tests).
