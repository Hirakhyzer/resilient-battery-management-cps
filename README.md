<p align="center">
  <img src="assets/rbm-cps-banner.png" alt="Resilient Battery Management Cyber-Physical System" width="100%">
</p>

# Resilient Battery Management Cyber-Physical System

[![CI](https://github.com/Hirakhyzer/resilient-battery-management-cps/actions/workflows/ci.yml/badge.svg)](https://github.com/Hirakhyzer/resilient-battery-management-cps/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Status](https://img.shields.io/badge/status-research%20prototype-orange)

A reproducible **cyber-physical systems (CPS)** research platform for studying resilient battery management with a reduced-order battery plant, noisy sensing, lossy/latent communications, a physics-based digital twin, residual anomaly detection, cyber/fault injection, and fault-aware supervisory control.

> **Safety and research-status notice:** this repository is a software simulation scaffold. Its parameters and controller thresholds are illustrative. It must not be used to configure a real battery charger, protection circuit, vehicle BMS, or thermal-safety system.

**v0.1.1 research update:** network delivery is causal and timestamped; stale/missing telemetry is explicitly marked and triggers a simulated zero-current safe-stop after the configured freshness limit. Step-applied current/cooling are logged separately from next-step control commands, with clearly labeled synthetic electrical-discharge and removed-heat energy quantities. See [CHANGELOG.md](CHANGELOG.md).

## Core research question

**Can a battery-management CPS remain observable and behave safely when sensor measurements are noisy, delayed, lost, faulty, or maliciously manipulated?**

## CPS architecture

<p align="center">
  <img src="assets/rbm-cps-architecture.png" alt="Resilient Battery Management CPS architecture" width="90%">
</p>

The closed-loop platform connects the physical battery plant to noisy sensing, fault/attack injection, networked communication, an edge BMS and digital twin, residual-based anomaly detection, and resilient supervisory control.

```text
Physical battery model
        ↓
  noisy sensors
        ↓
 fault / attack injection
        ↓
 communication network
        ↓
 edge BMS + digital twin
        ↓
 residual anomaly detector
        ↓
 resilient supervisor
        ↓
 current / cooling commands
        └──────────────→ physical plant
```

## What is implemented

- first-order SOC + electrical polarization + thermal battery plant;
- voltage, temperature, and SOC measurements with noise;
- packet loss and communication latency with original telemetry timestamps and configurable maximum age;
- temperature/voltage bias and replay fault injection;
- physics-based digital twin;
- transparent multi-signal residual anomaly detector;
- supervisory states: `NORMAL`, `DERATE`, `COOL`, `SAFE_STOP` (simulation only);
- end-to-end closed-loop simulation;
- explicit missing-data handling without bypassing the network and simulated fail-safe after telemetry expires;
- applied-versus-next-step command traces and synthetic discharge energy/removed heat accounting;
- scenario runner and plots;
- unit tests and GitHub Actions CI;
- CPS architecture, threat model, and research roadmap.

## Repository structure

```text
resilient-battery-management-cps/
├── assets/                 # Project banner, architecture, cover
├── configs/
├── data/
├── docs/
├── results/
├── scripts/
├── src/bmscps/
├── tests/
├── .github/workflows/
├── pyproject.toml
└── README.md
```

## Quick start

```bash
git clone https://github.com/Hirakhyzer/resilient-battery-management-cps.git
cd resilient-battery-management-cps
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e '.[dev]'
pytest
```

Run the baseline cyberattack/resilience demo:

```bash
python scripts/run_demo.py --config configs/baseline.json --out results/demo
```

Compare scenarios:

```bash
python scripts/run_scenarios.py
```

## Telemetry and energy accounting

`SimulationConfig.max_telemetry_age_steps` (default `3`) bounds the age of networked measurements. A packet first becomes available at its scheduled delivery step. Before any suitable telemetry arrives, or after the latest packet expires, the simulation issues a **zero-current SAFE_STOP command for the following step** and records missing measurements as `NaN`. The initial applied current is zero. No actual battery protection guarantee is claimed.

`packet_received` identifies a new arrival; `telemetry_valid` indicates whether a sufficiently fresh sample exists; `telemetry_age_steps` is the number of discrete steps since the sample was generated. Repeated use of a stale-but-valid packet does **not** count as another independent detector sample. The detector's persistence streak resets on a telemetry outage.

`current_command_a` and `cooling_power_w` are commands **selected at the end of the logged step** for use on the next step; `applied_current_a` and `applied_cooling_power_w` are inputs actually used in that step's plant integration. `time_s` denotes the end of the integration step, starting at `dt_s`.

The `discharge_energy_wh` time series approximates positive battery discharge as `max(0, terminal_voltage * applied_current) * dt_s / 3600`. `cooling_heat_removed_wh` integrates the **abstract thermal-removal command**, not cooling electricity demand. These quantities are simulation proxies, not measured cell energy or a validated efficiency result.

## Digital-twin residual principle

For each measured variable, the defender compares the cyber measurement with the physics-based prediction:

\[
r_k = y_k - \hat{y}_k
\]

The current baseline uses normalized residual thresholds and persistence so a single noisy sample does not immediately trigger an anomaly. This is intentionally interpretable and provides a baseline for later Kalman filters, change-point detection, or physics-informed machine learning.

## Included research scenarios

| Scenario | Purpose |
|---|---|
| Normal operation | establish false-alarm baseline |
| Temperature spoof | test thermal-measurement integrity |
| Voltage spoof | test electrical residual detection |
| Replay | test stale but plausible telemetry |
| Lossy network | study resilience to missing measurements |
| Added latency | study cyber delay versus closed-loop response |

## Next research extensions

1. equivalent-circuit parameter estimation and uncertainty;
2. EKF/UKF SOC estimation;
3. richer electro-thermal plant or PyBaMM co-simulation;
4. physics-informed anomaly classifier;
5. combined physical fault + cyberattack experiments;
6. adaptive/event-triggered telemetry;
7. parameter-sensitivity sweeps and longer synthetic/recorded-trace simulations.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md), and [`docs/RESEARCH_ROADMAP.md`](docs/RESEARCH_ROADMAP.md).

## Project identity

<p align="center">
  <img src="assets/rbm-cps-cover.png" alt="RBM-CPS project cover" width="360">
</p>

## Scientific integrity

Simulation outputs are synthetic and must not be described as experimental battery measurements. For publication, report parameter provenance, calibration data, uncertainty, detector thresholds, attack/fault definitions, random seeds, and held-out evaluation conditions.
