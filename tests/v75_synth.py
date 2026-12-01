"""Hand-built M15 candles for the spec v75 tests: an H4 uptrend whose protected low (~97.95) is swept by a quick dip,
then an H1 close back above the last small swing high, then a rally to the range high and beyond."""
from tests.v74_synth import frames

# warm-up range, drop to 98 (the protected low), rally to 112, pullback to 99.0, bounce to 99.6 (small swing high),
# quick dip to 97.6 (sweeps 97.95), straight back up through 99.6, rally to 114
SEGMENTS = ([(102, 8), (100, 8)] * 30 + [(98, 24), (102.5, 40), (104.2, 4), (112, 62), (99.0, 70), (99.6, 6),
                                         (97.6, 5), (100.4, 6), (114, 70)])


def build(segments=SEGMENTS):
    return frames(segments)
