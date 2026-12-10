# Gaze precision: first synthetic baseline (2026-12-10)

Run `node research/gaze_benchmark.cjs` from repository root. Ten deterministic seeds, 240 frames each at 20 Hz, four targets per sequence, coordinate noise, isolated outliers and short dropout. This measures filtering only, NOT accuracy of a camera or actual user gaze.

| Profile | P90 error (normalized) | RMS frame jitter | P90 jump displacement | Median acquire ms | P90 acquire ms | False-ready frames |
|---|---:|---:|---:|---:|---:|---:|
| EMA .42 (legacy approximation) | .0651 | .0550 | .3061 | 0 | 300 | 247 |
| comfort | .0109 | .0010 | 0 | 800 | 1150 | 0 |
| balanced | .0063 | .0013 | 0 | 550 | 750 | 0 |
| fast | .0075 | .0026 | 0 | 400 | 600 | 0 |

All profiles acquired 40/40 targets under this artificial scenario. The EMA comparator resets on missing samples and defines readiness differently; false-ready is a proxy, not a false message/selection count. Its median acquisition is inflated by resetting directly to new samples after dropout (not a fair mouse latency measurement). Normalized distances are dimensionless; no conversion to pixels or mm without geometry. Steady-state excludes first 1400ms of each target. Actual gaze error, drift, human fatigue, head motion and camera failures remain unmeasured.

## Next experiments
- Evaluate One Euro and Kalman alongside current filter using same seeds and additional held-out seeds; include slow pursuit, correlated noise, drift, sustained erroneous samples, variable FPS, head motion and blink bursts.
- Measure actual acquisition with timestamped targets, and independent raw vs filtered error, dropout, dwell and false activations.
- Collect a short voluntary adult-only on-device benchmark (no face images or video retained/exported); compare touch/mouse to gaze, independently validate calibration. Keep original consent and local-only model.
- Investigate appearance-based model and pose compensation: https://www.nature.com/articles/s41467-020-18360-5 ; https://onlinelibrary.wiley.com/doi/full/10.1155/2024/2644725 ; https://doi.org/10.1145/3494999 .
- No production change proposed yet. Keep experimental branch and draft PR; no merge or release until review.

The 0.13 build run 48603152131 was successful at time of inspection.