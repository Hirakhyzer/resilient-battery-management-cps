# Reproducibility Guide

Use this checklist for every experiment, figure, benchmark, or publication based on this repository.

## Record the software state

Capture the Git commit SHA, Python version, dependency versions, operating system, configuration file, random seed, and exact command used.

## Baseline commands

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
python scripts/run_demo.py --config configs/baseline.json --out results/demo
python scripts/run_scenarios.py
```

## Minimum metadata

For each run, record:

- battery-model parameters and initial SOC/temperature;
- simulation step size and duration;
- current/load profile;
- sensor-noise settings;
- network latency, packet-loss settings, source timestamps, and maximum telemetry age (the current model has no separate jitter mechanism);
- attack/fault type, magnitude, start time, and duration;
- detector thresholds/persistence;
- controller-state transitions;
- random seed.

## Evaluation metrics

The built-in `summarize` function reports packet-delivery and valid-telemetry fractions, mean age of valid telemetry (or `null` when none exists), synthetic discharge energy, abstract cooling heat removed, anomaly samples, peak temperature, minimum SOC and safe-stop occupancy. The time series also records the actual applied current/cooling separately from the next-step commands.

False-alarm rate, detection rate, detection delay, and SOC-estimation errors **require additional ground-truth labeling and analysis**; they are not automatically validated metrics of this baseline. An anomalous detector score is not evidence of confirmed physical battery failure.

After a telemetry outage, missing measurement and residual fields are `NaN` in the time series. JSON summaries use `null` rather than a fabricated score or telemetry age when no valid measurement exists.

## Provenance rules

- Label synthetic results as simulation data.
- Keep measured/recorded battery traces separate from generated traces.
- Cite literature-derived physical parameters.
- Separate tuned detector thresholds from held-out evaluation data.
- Preserve configs and seeds for every reported figure/table.

## Recommended experiment bundle

```text
experiment_name/
├── config.json
├── environment.txt
├── command.txt
├── seed.txt
├── summary.json
├── timeseries.csv
└── figures/
```

A result should be reproducible from a clean checkout of the recorded commit without hidden manual settings.
