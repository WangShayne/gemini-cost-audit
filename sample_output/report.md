# API cost audit

Price table note: EXAMPLE ONLY - invented numbers to show the format. Replace with prices from the provider's official pricing page before any real decision.

- Cost at old prices: **257.45 USD**
- Cost at new prices, no changes: **407.25 USD** (+58.2% vs old)
- Cost after suggested downgrades: **285.45 USD** (saves 121.8 USD, 29.9%)

| model | task | requests | old | new | downgrade to | routed | saving | why |
|---|---|---:|---:|---:|---|---:|---:|---|
| flash-main | extraction | 40000 | 45.75 | 91.5 | flash-lite | 10.05 | 81.45 | extraction usually tolerates a cheaper tier |
| flash-main | classification | 120000 | 22.65 | 45.3 | flash-lite | 4.95 | 40.35 | classification usually tolerates a cheaper tier |
| flash-main | code_generation | 8000 | 45.4 | 90.8 | — | 90.8 | 0.0 | task_type code_generation is quality-critical |
| flash-main | summarization_short | 30000 | 36.0 | 72.0 | — | 72.0 | 0.0 | flagged quality_sensitive |
| pro-main | reasoning | 3000 | 104.05 | 104.05 | — | 104.05 | 0.0 | task_type reasoning is quality-critical |
| flash-lite | tagging | 200000 | 3.6 | 3.6 | — | 3.6 | 0.0 | already on the cheapest tier in the table |

## Before you route anything
- Prices come from YOUR price table. Re-check them against the provider's official pricing page; this tool invents no prices.
- A downgrade suggestion is a cost statement, not a quality guarantee. Shadow-test the cheaper tier on real traffic first.
- Downgrade savings are medium-confidence estimates until shadow-tested; kept rows are high-confidence (no change).
- Cached-token savings assume your cache hit rate stays the same after routing; measure it again after the change.
