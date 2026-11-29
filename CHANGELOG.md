# Changelog

## v0.1.1 — 2026-11-29

- Preserve the original measurement step through network latency, with a backwards-compatible packet-only receive API.
- Remove the silent local-telemetry bypass when network packets are delayed or lost.
- Define explicit telemetry age and freshness limits, and use a simulated zero-current safe-stop when no usable packet exists.
- Keep missing measurements/residuals as missing values rather than fabricating observations. Do not count repeated stale packets as new detector evidence.
- Separate actual plant-applied actions from newly decided commands in recorded trajectories; align step end timestamps with the plant update.
- Record simulation-only battery discharge energy (Wh) and abstract heat removed by cooling (Wh), without claiming measured electricity use for cooling.
- Reject malformed, non-finite or invalid battery parameters, plant inputs, controller thresholds, anomaly thresholds, fault windows, and synthetic network settings.
- Expand regression coverage for network causality, total packet loss, stale telemetry, applied-action timing, energy proxy totals and input validity.
- Run CI on Python 3.10, 3.11, and 3.12, including the synthetic scenario smoke test.

This prototype remains a reduced-order synthetic study. It is not a validated physical battery model, safety-certified BMS, or evidence of real-world energy savings.

## v0.1.0

- Original reduced-order plant, network, digital twin, residual detector, supervisory controller, and synthetic fault scenarios.
