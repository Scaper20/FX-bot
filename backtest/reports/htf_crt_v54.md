# Spec v54 result: CRT on weekly and monthly candles

Spec: `docs/spec-v54-weekly-monthly-crt.md` (written before the run). Nine markets, Nov 2021 / mid-2022 - Nov 2026. Entry at C3's open, stop beyond C2's extreme + 2 spreads, after spread.

## Weekly CRT

| Setups | n | C3 closes the expected way | T50 hit vs chance (z) | T50 avg R, 1 / 2 candles | Opposite hit vs chance (z) | Opposite avg R, 1 / 2 candles | T50 R by half | Works |
|---|---|---|---|---|---|---|---|---|
| all | 472 | 52% | 76% vs 70% (+2.3) | +0.03 / +0.04 | 53% vs 52% (+0.3) | -0.02 / -0.03 | +0.01 / +0.05 | **YES** |
| tapped a zone (own TF) | 202 | 49% | 74% vs 69% (+1.5) | +0.02 / +0.02 | 47% vs 49% (-0.4) | -0.05 / -0.05 | -0.02 / +0.05 | no |
| tapped a zone (lower TF) | 334 | 52% | 77% vs 71% (+2.2) | +0.03 / +0.04 | 53% vs 52% (+0.4) | -0.01 / -0.03 | -0.01 / +0.07 | no |
| tapped either | 359 | 52% | 76% vs 70% (+2.2) | +0.03 / +0.03 | 52% vs 51% (+0.4) | -0.02 / -0.03 | -0.01 / +0.06 | no |
| tapped neither | 113 | 51% | 75% vs 71% (+0.8) | +0.04 / +0.07 | 54% vs 54% (-0.1) | -0.01 / -0.03 | +0.07 / +0.00 | no |

## Monthly CRT

| Setups | n | C3 closes the expected way | T50 hit vs chance (z) | T50 avg R, 1 / 2 candles | Opposite hit vs chance (z) | Opposite avg R, 1 / 2 candles | T50 R by half | Works |
|---|---|---|---|---|---|---|---|---|
| all | 93 | 51% | 77% vs 71% (+1.1) | +0.07 / +0.05 | 52% vs 51% (+0.1) | +0.00 / -0.02 | -0.07 / +0.19 | no |
| tapped a zone (own TF) | 16 | 44% | 90% vs 65% (+1.9) | +0.30 / +0.22 | 43% vs 50% (-0.4) | +0.07 / +0.11 | +0.08 / +0.35 | no |
| tapped a zone (lower TF) | 37 | 46% | 83% vs 69% (+1.5) | +0.14 / +0.09 | 48% vs 49% (-0.2) | -0.06 / -0.09 | -0.07 / +0.25 | no |
| tapped either | 41 | 51% | 84% vs 66% (+2.0) | +0.24 / +0.20 | 52% vs 50% (+0.2) | +0.08 / +0.04 | -0.07 / +0.39 | no |
| tapped neither | 52 | 50% | 72% vs 74% (-0.4) | -0.06 / -0.06 | 52% vs 52% (-0.0) | -0.06 / -0.06 | -0.07 / -0.05 | no |

**Primary (weekly CRT, all setups, T50, one week): WORKS.**

Versions that meet the rule: Weekly CRT, all, T50.
