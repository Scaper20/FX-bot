# Spec v65: CRT option history with the current rules

The CRT trades the live rules placed on the spec v61 replay (8 pairs, Jun 2022 - Nov 2026). Old = ranked with the current history (2021-24, spec v1.3 rules); new = ranked with the history rebuilt with the current CRT rules. Changed picks re-scored with the v62 simulator; a dropped card or an order that never filled counts as 0R. Cells: avg R · total R.

Old picks reproduced by the rebuild: 408 of 408. Picks changed by the new history: 372; cards dropped: 0.

| Part | Trades | Old | New |
|---|---|---|---|
| main | 138 | +0.51 · +70.3 | -0.15 · -20.4 |
| fresh | 66 | +0.44 · +29.3 | +0.21 · +13.7 |
| other | 204 | +0.44 · +89.3 | -0.09 · -18.8 |
| before 2024 | 124 | +0.55 · +68.3 | +0.10 · +12.1 |
| from 2024 | 284 | +0.42 · +120.5 | -0.13 · -37.6 |
| 2025-26 | 183 | +0.51 · +92.7 | -0.13 · -23.3 |
| all | 408 | +0.46 · +188.8 | -0.06 · -25.5 |

On the 372 changed trades: old +0.52R (+192.6), new -0.06R (-21.7).

**Verdict: keep the current history** (pre-registered rule).

