# Spec v60: CRT shape and confluence filters

CRT backtest options 2021-26 (GBP/USD, gold); 2021-24 (EUR/USD and the five other pairs). Ore's rules, M1 management, spread <= 30% of risk; each setup counted once. Cells: setups · avg R. v60 rule.

| Filter | Main | Fresh | Other | Before 2024 | From 2024 | All | Pass |
|---|---|---|---|---|---|---|---|
| **all setups** | 648 · +0.20 | 204 · +0.30 | 929 · +0.06 | 1034 · +0.16 | 747 · +0.10 | 1781 · +0.14 | |
| 1-candle ranges only (k = 1) | 598 · +0.22 | 192 · +0.30 | 856 · +0.07 | 948 · +0.17 | 698 · +0.12 | 1646 · +0.15 | no |
| skip the deepest third of sweeps | 427 · +0.09 | 122 · +0.46 | 637 · +0.01 | 680 · +0.14 | 506 · +0.02 | 1186 · +0.09 | no |
| skip the shallowest third of sweeps | 437 · +0.26 | 143 · +0.23 | 606 · +0.11 | 706 · +0.15 | 480 · +0.23 | 1186 · +0.18 | no |
| C2 closes deep back inside (top two thirds of close position) | 455 · +0.19 | 123 · +0.36 | 609 · +0.02 | 678 · +0.15 | 509 · +0.09 | 1187 · +0.12 | no |
| C2 closes shallow (bottom two thirds of close position) | 420 · +0.25 | 140 · +0.31 | 627 · +0.05 | 694 · +0.15 | 493 · +0.15 | 1187 · +0.15 | no |
| skip small ranges | 646 · +0.19 | 204 · +0.30 | 0 | 382 · +0.32 | 468 · +0.14 | 850 · +0.22 | no |
| sweep ratio: skip the top third | 426 · +0.17 | 132 · +0.23 | 629 · +0.08 | 678 · +0.11 | 509 · +0.15 | 1187 · +0.13 | no |
| sweep ratio: skip the bottom third | 447 · +0.18 | 127 · +0.20 | 613 · +0.09 | 699 · +0.16 | 488 · +0.09 | 1187 · +0.13 | no |
| killzone only | 305 · +0.12 | 94 · +0.09 | 455 · +0.10 | 498 · +0.21 | 356 · -0.03 | 854 · +0.11 | no |
| with the D1 trend only (not backed-only) | 406 · +0.21 | 127 · +0.39 | 577 · +0.01 | 655 · +0.14 | 455 · +0.10 | 1110 · +0.13 | no |
| HTF zone backing (FVG or OB) only | 535 · +0.21 | 175 · +0.27 | 764 · +0.10 | 856 · +0.19 | 618 · +0.12 | 1474 · +0.16 | no |
| M15 MSS too (mtf_mss) | 6 · -1.00 | 2 · +1.94 | 10 · -0.85 | 13 · -0.55 | 5 · -0.70 | 18 · -0.59 | no |
| an LTF FVG in the move (has_fvg) | 437 · +0.36 | 118 · +0.45 | 498 · +0.08 | 584 · +0.22 | 469 · +0.26 | 1053 · +0.24 | **YES** |
| an LTF order block in the move (has_ob) | 556 · +0.29 | 169 · +0.29 | 728 · +0.09 | 838 · +0.19 | 615 · +0.18 | 1453 · +0.19 | no |
| HTF MSS | 53 · +0.84 | 14 · +0.97 | 81 · -0.04 | 91 · +0.26 | 57 · +0.55 | 148 · +0.37 | no |
| MSnR level at the sweep | 350 · +0.29 | 86 · +0.15 | 458 · +0.11 | 525 · +0.22 | 369 · +0.14 | 894 · +0.19 | no |

**Passes:** an LTF FVG in the move (has_fvg)
