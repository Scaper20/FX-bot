# Spec v50 result: IRL/ERL H1 FVG in premium/discount, best entry, best wait

Spec: `docs/spec-v50-irl-erl-fvg-pd.md` (written before the run). After spread, 3R, 5-day time stop. 222 rows tried.

Live IRL/ERL on the same data: main 24 · +0.46R, fresh 32 · +0.10R, other 81 · +0.45R.

**Rows meeting the rule: 0 of 222.**

## Best 15 rows by main-set average (at least 30 main trades)

| Bias | Zone | TF | Entry | Wait | Main (trades · avg R) | Fresh | Other | Pooled | Rule |
|---|---|---|---|---|---|---|---|---|---|
| B | none | M15 | LFVG | 2h | 39 · +0.69 | 23 · +0.04 | 67 · -0.19 | +0.12 | no |
| A | none | M5 | LFVG | 1h | 30 · +0.63 | 27 · -0.58 | 75 · -0.08 | -0.02 | no |
| A | none | M15 | LFVG | 2h | 32 · +0.63 | 36 · -0.20 | 60 · -0.30 | -0.04 | no |
| A | H1 | M5 | OB | 4h | 38 · +0.47 | 39 · -0.32 | 100 · -0.20 | -0.08 | no |
| B | H1 | M5 | OB | 2h | 33 · +0.47 | 30 · -0.76 | 60 · -0.12 | -0.12 | no |
| A | none | M5 | OB | 2h | 42 · +0.44 | 39 · -0.41 | 88 · -0.33 | -0.16 | no |
| A | H1 | M15 | E1 | 2h | 37 · +0.43 | 36 · +0.14 | 89 · -0.26 | -0.01 | no |
| A | H4 | M15 | E1 | 2h | 36 · +0.42 | 42 · +0.16 | 97 · -0.17 | +0.03 | no |
| A | H1 | M5 | OB | 8h | 45 · +0.40 | 49 · -0.46 | 123 · -0.18 | -0.12 | no |
| A | H1 | M5 | OB | 24h | 53 · +0.27 | 55 · -0.39 | 140 · -0.08 | -0.07 | no |
| B | H4 | M5 | OB | until closed through | 38 · +0.26 | 41 · -0.70 | 87 · -0.32 | -0.28 | no |
| B | none | M5 | OB | 2h | 63 · +0.26 | 59 · -0.50 | 123 · -0.19 | -0.15 | no |
| B | H1 | M5 | OB | 8h | 56 · +0.24 | 59 · -0.48 | 104 · -0.15 | -0.14 | no |
| B | H1 | M15 | E1 | 2h | 33 · +0.23 | 37 · +0.43 | 92 · -0.10 | +0.09 | no |
| B | H4 | M5 | OB | 8h | 30 · +0.23 | 30 · -0.74 | 70 · -0.43 | -0.35 | no |

## Premium/discount (median of the row averages)

| Zone | Rows | Main | Fresh | Other |
|---|---|---|---|---|
| none | 74 | -0.05 | -0.09 | -0.15 |
| H1 | 74 | -0.07 | -0.04 | -0.15 |
| H4 | 74 | -0.10 | -0.01 | -0.15 |

## Entry (median of the row averages)

| Entry | Rows | Main | Fresh | Other |
|---|---|---|---|---|
| E1 | 72 | -0.09 | +0.04 | -0.15 |
| OB | 72 | +0.10 | -0.36 | -0.16 |
| LFVG | 72 | -0.07 | -0.08 | -0.14 |
| H1FVG | 6 | -0.01 | -0.01 | -0.09 |

## Wait for the MSS (median of the row averages; LTF entries)

| Wait | Rows | Main | Fresh | Other |
|---|---|---|---|---|
| 1h | 36 | +0.07 | -0.28 | -0.13 |
| 2h | 36 | +0.39 | +0.02 | -0.17 |
| 4h | 36 | -0.04 | -0.04 | -0.19 |
| 8h | 36 | -0.10 | -0.04 | -0.16 |
| 24h | 36 | -0.10 | -0.05 | -0.14 |
| until closed through | 36 | -0.08 | -0.06 | -0.11 |

**Verdict: no row meets the rule; the live IRL/ERL stays as it is.**
