# Mi Voz — Benchmark issue #1 (v1)

Experimental only, based on main v0.20. No APK publication, no signing keys, no changes to main. Node >=18, no dependencies. Source: root JS modules (not a camera or WebView test).

## Run
From repo root:
```sh
node benchmarks/eye_tracking.cjs --self-test
node benchmarks/eye_tracking.cjs --seed 1729 > report.json
node benchmarks/eye_tracking.cjs --seed 1730
node benchmarks/eye_tracking.cjs --replay local-session.json
```
baseline-1729.json is the initial synthetic result; do not overwrite it when changing filters. Keep seed 1729 for regressions and use additional seeds for sensitivity. Compare only matching modes/geometries. Record commit, device, app version, profile, lighting, viewing distance, orientation and session in a separate local anonymous metadata file.

## Design
24 held-out random fixation targets, 4 s each; 10 s moving target; 24 card trials, 6 s each, 1.2 s rest before each, 60 s extra rest. 30 Hz synthetic timestamps. 9 calibration points with 24 samples each. Fixed noise, drift, spikes and gaps; same cursor input for raw linear, Comfort, Balanced, Fast, adaptive Comfort. Direct photo classification uses independent synthetic grayscale arrays (not real eye photos), 18 training samples/class and fresh validation samples, 4 cards plus rest. It uses the production PhotoGaze.Hold 1500 ms. Cursor selection uses hypothetical rectangular targets and GazeStability.Dwell; it is not the current production photo board. Any selection during fixation/tracking/rest or repeat is counted as false; rest false is reported separately. Mouse/touch comparison must use real replay, not synthetic claims.

## Real test protocol (adult volunteer, local only)
1. Motorola Edge 70 on a stable stand, portrait, approximately 35–45 cm, record actual distance and light. Disable voice, avoid any communication/actuation side effects. No minors, images, face/iris features, names or audio in exported files.
2. Calibrate the current model on its own 9 targets; then use 24 random targets (seeded, independent from calibration, same positions per mode). Record each for 4 s, even if no signal. Hide pointer feedback for static accuracy; enable it for selection. Fixation window 1800 ms to end. Use 10 s moving target and 24 four-card selections, 6 s timeout, 1.2 s neutral between trials and at least 60 s rest. Repeat on a second session, change order of modes and include lighting/head-position changes separately. Use breaks.
3. Capture timestamps on monotonic clock, normalized target and rendered point in the SAME actual field (not display resolution), validity, readiness and selection event. Log the timestamp when target is shown, not first valid frame. Sample continuously including nulls. For photo board use expected slot strings "1".."4", point null, valid = classifier returned a slot, fire = actual selection event. Slot 0 is rest. Do not export templates or feature arrays.
4. Repeat same target sequence/geometry using Bluetooth mouse and touch, selection by click/tap. Also compare common 1500 ms dwell in a separate condition. For touch, fixation and tracking require continuous contact; no touch is missing, not zero error. Keep acquisition and total selection latency distinct. Counterbalance ordering, record failures/timeouts. No clinical equivalence claim.
5. Current replay consumes this numeric schema. **Live recorder/UI wiring and on-device tests are not yet implemented**. The JSON below is illustrative, not a measured session. Do not fabricate camera results.
```json
{"source":"camera","version":"0.20","session":"adult-001","geometry":{"width_css":400,"height_css":800},"trials":[{"kind":"selection","expected":"1","start_ms":0,"end_ms":6000,"frames":[{"t":0,"target":{"x":0.25,"y":0.25},"point":null,"valid":false,"ready":false,"fire":null},{"t":1600,"target":{"x":0.25,"y":0.25},"point":null,"valid":true,"ready":true,"fire":"1"}]}]}
```
Kinds: fixation, tracking, selection, rest. Times relative to each trial, strictly increasing. Every frame has boolean valid; point/target {x,y} or null, fire null or matching expected string. Optional width_mm/height_mm are measured physical FIELD dimensions (not guessed DPI). Missing timestamps beyond 100 ms count as loss. Loss includes invalid output, not only camera dropout. Record raw sensor validity separately in future instrumentation. Rest and timeout never omitted. Replay does not upload anything. Do not commit sessions.

## Definitions and proposed engineering gates
P90 nearest rank; error is Euclidean CSS px using per-axis geometry; dispersion RMS around each fixation centroid, averaged across targets; drift is distance between first and second halves of valid settled samples, averaged; acquisition = first entry into 3.5% diagonal radius sustained 200 ms, missing acquisitions counted separately. This includes synthetic target presentation/user reaction, not hardware end-to-end latency. Hardware latency requires external timing measurement. Tracking P90 uses all valid moving frames. Selection time includes dwell and acquisition, only successes, always report hit count/timeouts. False activation includes wrong, repeat, and non-selection events. Null metric means not applicable/no observations, never zero. These gates are proposed, not clinical:
- P90 <= 3% diagonal; RMS <= 1%; drift <= 1%.
- 24/24 fixation acquisition reported, acquisition P90 <= 500 ms.
- >= 95% correct card trials; P90 selection <= 2500 ms at 1500 ms dwell.
- Zero false activations in rest and no duplicate/wrong selections; loss <= 5%.
- On identical independent sessions, improve baseline P90 >= 20%, RMS >= 25%, with tracking P90 no worse by >10%, acquisition P90 no worse by >100 ms, no increase in false activations or loss >2 percentage points. Treat failures as a finding, not a reason to lower gates. Report per condition and raw counts. Need additional human sessions before generalization.

## Initial findings
Synthetic seed 1729: raw P90 24.988 px vs Comfort 13.185 px, RMS 13.619 vs 3.619 px. Comfort acquisition 800 ms and tracking P90 52.8 px, vs Fast 400 ms / 34.381 px. Raw/filtered hypothetical card modes have false activations (including non-selection trials). Photo synthetic 24/24 with 0 false activations; synthetic patterns are artificially distinguishable, not evidence of real performance. No filter passes every proposed gate. Actual eye lab validation currently measures raw prediction, not filtered cursor. Existing APK CI is separate and not run here.
