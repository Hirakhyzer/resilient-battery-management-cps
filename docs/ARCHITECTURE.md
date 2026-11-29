# CPS Architecture

<p align="center">
  <img src="../assets/rbm-cps-architecture.png" alt="Resilient Battery Management CPS architecture" width="95%">
</p>

The platform separates the system into five inspectable layers:

1. **Physical plant** — reduced-order battery electrical and thermal dynamics.
2. **Sensing** — noisy SOC, terminal-voltage, and temperature measurements.
3. **Communication** — packet loss and discrete latency.
4. **Cyber intelligence** — a digital twin predicts expected behavior; residuals drive anomaly detection.
5. **Supervisory control** — normal, derated, cooling, and simulated safe-stop states.

```text
Battery plant -> sensors -> attack/fault injection -> network -> residual detector
     ^                                                   |              |
     |                                                   v              v
     +--------------- current/cooling <- controller <- digital twin <- measurements
```

The design is intentionally modular for later software-only co-simulation, parameter sweeps, or playback of independently obtained recorded traces. Its current experiments require no physical hardware.

## Causal network and controller timing

The discrete network stores both the source step and scheduled arrival step. The controller never reads the locally generated measurement before network delivery. A configurable maximum telemetry age bounds the use of old packets, and an outage invokes a simulated zero-current state. New packets, accepted stale packets and invalid/absent packets are separately observable in the trace. The plant acts on the **previously selected** control command, so recorded applied actions and next-step commands remain distinct.

## Research metrics

Useful system-level metrics include detection delay, false-alarm rate, missed-detection rate, maximum temperature excursion, SOC-estimation error, packet delivery ratio, controller-state occupancy, and performance degradation under combined network/measurement faults.
