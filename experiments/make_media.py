"""Infographic + animation for iot-energy-lab, from results/iot.csv. Battery drain is the linear drain implied by each policy's average current."""
import os, sys, csv, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from media_kit import *
FIG = os.path.join(HERE, "..", "figures"); RES = os.path.join(HERE, "..", "results")
R = [r for r in csv.DictReader(open(os.path.join(RES, "iot.csv"))) if r["exp"] == "policy"]
POL = ["periodic-10s", "periodic-60s", "periodic-300s", "change-trigger(10s)", "adaptive(10-300s)"]
m = lambda p, c: float(np.mean([float(r[c]) for r in R if r["policy"] == p]))


def info():
    infographic(os.path.join(FIG, "infographic.png"), kicker="iot-energy-lab  |  low-power IoT",
        title="A sensor node on one coin cell: report often and die young, or report rarely and miss the moment?",
        story="A smoke detector that checks the room every second would flatten its battery in weeks; one that checks hourly might miss the fire. "
              "This lab tests a reporting policy that stays quiet while nothing changes and speeds up when something does, written in portable C so it could run on a real chip.",
        steps=[("Model the node", "Sleep, wake, sample, transmit and receive each have a current and a duration. The values are placeholders, not a datasheet."),
               ("Compare policies", "Fixed-interval reporting, change-triggered reporting and an adaptive policy face the same temperature signals and events."),
               ("Stress the assumptions", "Sweep link quality and each power parameter to see which ones actually move battery life.")],
        stats=[(f"{m('adaptive(10-300s)','life_years'):.1f} vs {m('periodic-10s','life_years'):.1f} y", "estimated battery life of the adaptive policy vs reporting every 10 s"),
               (f"{m('adaptive(10-300s)','event_latency_s'):.0f} s", f"mean delay to report an event, against {m('periodic-10s','event_latency_s'):.1f} s for 10 s periodic reporting"),
               ("218 B", "flash for the portable C policy on a Cortex-M33, with no helper calls")],
        caveat="The power profile is an illustrative placeholder, not Silicon Labs or any vendor data, so lifetimes are relative. Replace it with measured current from an energy profiler before quoting years. Synthetic signals only.",
        accent="green", repo="github.com/olamida/iot-energy-lab")


def anim():
    names = {"periodic-10s": "Report every 10 s", "periodic-60s": "Report every 60 s", "periodic-300s": "Report every 300 s", "change-trigger(10s)": "Report on change", "adaptive(10-300s)": "Adaptive (10-300 s)"}
    life = {p: m(p, "life_years") for p in POL}; lat = {p: m(p, "event_latency_s") for p in POL}; top = max(life.values()) * 1.05
    cols = [ACC["coral"], ACC["amber"], "#b08a3e", ACC["indigo"], ACC["teal"]]
    fig, _, _ = stage(10.4, 5.6, "Same coin cell, five reporting policies", "Drain implied by each policy's average current (results/iot.csv, 30 seeds). Placeholder power values.")
    ax = fig.add_axes([0.20, 0.17, 0.66, 0.64]); ax.set_xlim(0, top); ax.set_ylim(-0.6, 4.6); ax.invert_yaxis(); ax.set_yticks(range(5)); ax.set_yticklabels([names[p] for p in POL], fontsize=10)
    ax.set_xlabel("time [years]")
    for j in range(5): ax.barh(j, life[POL[j]], color="#ece7db", height=0.62, zorder=1)
    bars = ax.barh(range(5), [life[p] for p in POL], color=cols, height=0.62, zorder=2); tx = [ax.text(0, j, "", va="center", fontsize=10, fontweight="bold") for j in range(5)]
    clock = fig.text(0.965, 0.915, "", ha="right", fontsize=17, fontweight="bold"); ct = caption(fig, ""); n = 80
    def upd(i):
        t = min(i / 62, 1.0) * top
        for j, p in enumerate(POL):
            rem = max(life[p] - t, 0); bars[j].set_width(rem)
            tx[j].set_position((rem + 0.08, j)); tx[j].set_text(f"{life[p]:.1f} y  |  event delay {lat[p]:.0f} s" if rem == 0 else "")
            if rem == 0 and life[p] > 0: tx[j].set_position((0.08, j))
        clock.set_text(f"year {t:.1f}"); ct.set_text("Frequent reporting empties the cell first; slower policies last longer but notice events later (right-hand numbers).")
    print("gif", render_gif(fig, upd, n, os.path.join(FIG, "anim_battery.gif"), fps=14, colors=64, hold_last=16))
if __name__ == "__main__": info(); anim()
