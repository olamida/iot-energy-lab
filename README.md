# iot-energy-lab

![ci](https://github.com/olamida/iot-energy-lab/actions/workflows/ci.yml/badge.svg)

**Question:** for a coin-cell sensor node on a low-power wireless SoC, how much battery life does a smarter
*reporting policy* buy, and what does it cost in data quality and responsiveness? Simulation only; no hardware.

The reporting policy is **portable integer C** (`c/report_policy.c`, 218 bytes on Cortex-M33, no helper calls,
no division, no heap) that is compiled for the host, driven by a Python energy simulator over ctypes, and
cross-compiled for Cortex-M33 / M0+ / AVR to measure size. The structure follows the energy-mode thinking used by
Silicon Labs EFR32-class parts (active, sleep, deep sleep, stop, shutoff), so the same policy and model can be
re-parameterised for a Series 2 target.

![results](figures/fig_iot.png)

## At a glance

![Infographic summarising the iot-energy-lab results](figures/infographic.png)

![Animation: Animated from results/iot.csv (30 seeds): battery drain under five reporting policies. Power values are placeholders.](figures/anim_battery.gif)

*Animated from results/iot.csv (30 seeds): battery drain under five reporting policies. Power values are placeholders. Regenerate with `python experiments/make_media.py`.*

## Research context

**Problem.** Battery-powered sensor nodes (cold chain, agriculture, buildings, remote grid assets) are costly to maintain, and their lifetime depends more on the wake-up schedule than on the payload. Teams need to choose a reporting policy *before* hardware exists, and to know which parameters the conclusion is sensitive to. **Decision it informs:** whether adaptive wake-up scheduling is worth implementing, and which hardware numbers must be measured first.

**Published methods this repository implements or compares.**
* **Adaptive duty cycling**: the adaptive policy is a battery-only analogue of the harvesting-aware adaptive duty cycling studied by Kansal et al. (2007).
* **Energy-mode accounting** (active, sleep, deep sleep, stop, shutoff) as in vendor application notes such as AN0027; radio duty-cycling MACs such as B-MAC (Polastre et al. 2004) are background and are *not* modelled.
* **One-at-a-time sensitivity analysis** (+/-50%) so the result is not mistaken for a hardware claim.

**Industry tools this maps to (next steps, not used here).** Simplicity Studio Energy Profiler / Advanced Energy Monitor on a Silicon Labs EFR32 dev kit (measurement), Contiki-NG Energest, ns-3 energy models, Zephyr power management. The next step is to port `rp_step()` to one of these and replace the placeholder profile with measurements.

**Open research questions.**
* How do the rankings change with a *measured* power profile and real sleep-state leakage?
* How do protocol effects (Thread parent polling, BLE connection events) change the cost of a wake-up?
* What happens with energy harvesting and battery self-discharge instead of a fixed coin cell?


> **Important:** every current/time number in `PowerProfile` is an **illustrative placeholder**, *not* a Silicon Labs
> specification. I could not verify datasheet values from this environment. Replace them with your target's datasheet
> values or energy-profiler measurements before drawing conclusions about a real product. The sensitivity analysis
> below shows which numbers matter.

## Setup
Synthetic temperature: diurnal swing + sensor noise + ~6 "door-open" events/day (step of 2-5 C decaying over ~10 min).
A node wakes, samples, optionally transmits (up to 3 retries, link success 0.9). Gateway holds the last received value.
7 simulated days x 30 seeds; battery life is extrapolated from average current (coin cell, 225 mAh x 0.7 usable).
Policies: always-transmit periodic (10/60/300 s), `change-trigger` (wake every 10 s, send on deadband), `adaptive`
(wake period 10 s when the signal moves, doubling up to 120 or 300 s when quiet; heartbeat every 600 s).

## Results (`results/summary.md`)
| policy | battery life (years) | mean error (0.01 C) | event latency (s) | TX attempts/day |
|---|---|---|---|---|
| periodic-10s | 2.40 | 4.1 | 4 | 9600 |
| periodic-60s | 6.16 | 5.1 | 28 | 1599 |
| periodic-300s | 8.23 | 10.0 | 151 | 320 |
| change-trigger(10s) | 5.01 | 8.2 | 5 | 200 |
| adaptive(10-120s) | 8.08 | 10.8 | 59 | 178 |
| adaptive(10-300s) | 8.44 | 13.6 | 146 | 165 |

1. **Transmitting less is not enough**: change-trigger sends 8x less than periodic-60s yet lives *shorter* (5.0 vs 6.2 y),
   because it still wakes and samples every 10 s. Adaptive *wake-up* scheduling is what pays.
2. **Adaptive(10-120s) lives about as long as periodic-300s (8.08 vs 8.23 y) with 2.6x lower event latency (59 vs 151 s)**;
   its mean error is similar to periodic-300s (10.8 vs 10.0 centi-deg) and about 2x that of periodic-60s (5.1).
3. **In this model sleep current and usable battery fraction dominate** (sensitivity: sleep +-50% moves periodic-60s from 9.4 to 4.6 y;
   radio current/time moves it by < 1 y). So the conclusion "wake-ups, not packets, are the cost" depends on the sleep floor
   being low; with a leaky sleep state or a much more expensive radio the ranking could change. Check with real numbers.
4. Confidence intervals are ~0 because seeds only change noise and events, not the power model; they do **not** include parameter uncertainty (see sensitivity).

## Limitations
* Placeholder power profile; no battery self-discharge, temperature, voltage droop, or radio duty-cycle/protocol details (BLE connection events, Thread parent polling, etc.).
* One synthetic signal family; event detection defined as a delivered report >= 1 C from baseline within 15 min.
* Footprint is compile-only (clang -Os, `results/footprint.csv`): 218 B (M33), 204 B (M0+), 392 B (AVR), zero library calls. Byte counts depend on the compiler version, and there are no cycle counts.

## Next steps on real tooling
Port `rp_step()` into a Simplicity Studio sleeptimer/event-driven example and measure with the Energy Profiler on a dev kit; replace the profile with measured numbers.

## Reproduce
```bash
pip install numpy matplotlib pytest
PYTHONPATH=src python -m pytest -q tests        # 9 passed
python experiments/run_experiments.py           # ~40 s
python experiments/summarize.py && python experiments/make_figures.py && python experiments/measure_footprint.py
```
MIT licensed.

## References

1. Kansal, A., Hsu, J., Zahedi, S. and Srivastava, M. B. (2007). Power management in energy harvesting sensor networks. *ACM Transactions on Embedded Computing Systems*.
2. Polastre, J., Hill, J. and Culler, D. (2004). Versatile low power media access for wireless sensor networks (B-MAC). *ACM SenSys 2004*.
3. Silicon Labs, AN0027 *Energy Optimization* (EFM32 family application note; defines energy modes EM0-EM4). https://www.silabs.com/documents/public/application-notes/AN0027.pdf
