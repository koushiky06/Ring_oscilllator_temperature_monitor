"""
Steps 8-10: Electro-thermal model of a power MOSFET in a buck converter.

Computes conduction + switching losses, runs them through a Foster thermal
network (junction-to-case) plus a heatsink, and works out what a ring oscillator
attached to the device would see.

Input : ../part1/ro_cal.json   (RO frequency vs temperature from Part 1)
Output: true_temps.csv         (true temperatures at every measurement instant)
        ro_periods_fs.txt      (RO period in femtoseconds per measurement, for the Verilog testbench)
        thermal_sim.png        (losses and temperatures over time)

All device numbers below are EXAMPLE values. Replace them with your own device's datasheet.
"""
import json

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ------------------------------------------------------------------ settings
# Converter operating point
V_IN = 400.0          # V
V_OUT = 200.0         # V
F_SW = 50e3           # switching frequency, Hz
DUTY = V_OUT / V_IN

# Load-current profile: (start time s, current A)
LOAD_PROFILE = [(0, 15.0), (200, 25.0), (400, 10.0)]
T_END = 600.0         # s

# MOSFET (example values; take yours from the datasheet)
RDS_ON_25 = 0.060     # ohm at 25 C
RDS_TC = 0.004        # fractional rise in Rds(on) per C
E_SW_REF = 250e-6     # Eon + Eoff in J at the reference point below
V_REF, I_REF = 400.0, 20.0

# Foster network junction-to-case, fitted to the datasheet Zth(j-c) curve
R_FOSTER = np.array([0.04, 0.12, 0.22, 0.12])     # K/W (sum = Rth(j-c) = 0.5 K/W)
TAU_FOSTER = np.array([2e-5, 3e-4, 3e-3, 3e-2])   # s

# Interface and heatsink
R_CS = 0.3            # case-to-sink thermal pad, K/W
R_SA = 1.2            # sink-to-ambient, K/W
TAU_SA = 90.0         # heatsink thermal time constant, s
T_AMB = 30.0          # ambient, C

# Where the ring oscillator sits:
#   "case"  : external CMOS chip glued to the device case (lags the case temperature)
#   "ondie" : RO integrated on the power die (sees the junction temperature directly)
SENSOR_LOCATION = "case"
TAU_SENSOR = 2.0      # s, thermal lag between case and the glued-on sensor chip

DT = 0.05             # simulation step, s
MEAS_INTERVAL = 5.0   # one temperature measurement every 5 s


def load_current(t):
    i = LOAD_PROFILE[0][1]
    for t_start, current in LOAD_PROFILE:
        if t >= t_start:
            i = current
    return i


def main():
    cal = json.load(open("C:/Users/Koushik Y/OneDrive/Documents/ro_temp_project/part-1/ro_cal.json"))
    cal_t, cal_f = np.array(cal["temps"]), np.array(cal["freqs"])

    n_steps = int(round(T_END / DT)) + 1
    t = np.arange(n_steps) * DT
    keys = ["P", "Tj", "Tc", "Ths", "Tsens"]
    out = {k: np.zeros(n_steps) for k in keys}

    x = np.zeros(len(R_FOSTER))       # temperature rise across each Foster RC
    t_hs = T_AMB
    t_sens = T_AMB
    t_j = T_AMB
    a_f = np.exp(-DT / TAU_FOSTER)    # exact discrete update for each RC
    a_hs = np.exp(-DT / TAU_SA)
    a_s = np.exp(-DT / TAU_SENSOR)

    for k in range(n_steps):
        i_load = load_current(t[k])
        # Losses use the previous junction temperature (electro-thermal coupling)
        rds = RDS_ON_25 * (1 + RDS_TC * (t_j - 25))
        p_cond = i_load**2 * rds * DUTY
        p_sw = E_SW_REF * (V_IN / V_REF) * (i_load / I_REF) * F_SW
        p = p_cond + p_sw

        x = x * a_f + R_FOSTER * p * (1 - a_f)
        t_hs = T_AMB + (t_hs - T_AMB) * a_hs + R_SA * p * (1 - a_hs)
        t_c = t_hs + R_CS * p
        t_j = t_c + x.sum()

        target = t_c if SENSOR_LOCATION == "case" else t_j
        t_sens = target if SENSOR_LOCATION == "ondie" else t_sens * a_s + target * (1 - a_s)

        for key, val in zip(keys, (p, t_j, t_c, t_hs, t_sens)):
            out[key][k] = val

    # ---- Sample at the measurement instants ----
    step = int(round(MEAS_INTERVAL / DT))
    idx = np.arange(0, n_steps, step)
    t_meas = out["Tsens"][idx]
    if t_meas.max() > cal_t.max() or t_meas.min() < cal_t.min():
        print(f"WARNING: sensor temperature {t_meas.min():.1f}-{t_meas.max():.1f} C leaves the "
              f"calibrated range {cal_t.min():.0f}-{cal_t.max():.0f} C; values will be clipped.")
    f_ro = np.interp(t_meas, cal_t, cal_f)            # RO frequency at each measurement
    period_fs = np.round(1e15 / f_ro).astype(np.int64)

    with open("true_temps.csv", "w") as fh:
        fh.write("window,time_s,power_W,Tj_C,Tcase_C,Tsink_C,Tsensor_C,f_ro_Hz\n")
        for w, k in enumerate(idx):
            fh.write(f"{w},{t[k]:.2f},{out['P'][k]:.3f},{out['Tj'][k]:.4f},{out['Tc'][k]:.4f},"
                     f"{out['Ths'][k]:.4f},{out['Tsens'][k]:.4f},{f_ro[w]:.1f}\n")
    np.savetxt("ro_periods_fs.txt", period_fs, fmt="%d")

    print(f"Sensor location : {SENSOR_LOCATION}")
    print(f"Peak power      : {out['P'].max():.1f} W")
    print(f"Peak Tj         : {out['Tj'].max():.1f} C   Peak Tcase: {out['Tc'].max():.1f} C")
    print(f"Measurements    : {len(idx)} (one every {MEAS_INTERVAL:.0f} s)")
    print("Wrote true_temps.csv, ro_periods_fs.txt, thermal_sim.png")

    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax[0].plot(t, out["P"], color="tab:red")
    ax[0].set_ylabel("MOSFET loss (W)"); ax[0].grid(alpha=.3)
    ax[0].set_title("Buck converter MOSFET: losses and temperatures")
    for key, lab in (("Tj", "Junction"), ("Tc", "Case"), ("Ths", "Heatsink"), ("Tsens", "RO sensor")):
        ax[1].plot(t, out[key], label=lab)
    ax[1].set_xlabel("Time (s)"); ax[1].set_ylabel("Temperature (°C)")
    ax[1].legend(); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig("thermal_sim.png", dpi=130)

if __name__ == "__main__":
    main()
