# Ring Oscillator-Based Temperature Sensing of Power Devices

A fully digital on-chip and case-mounted temperature monitoring system for power semiconductor devices (MOSFETs/IGBTs). The project models the complete end-to-end chain in simulation—from a 0.18 µm CMOS ring oscillator in SPICE and a 4-stage Foster electro-thermal buck-converter model in Python, to a synthesizable Gray-code synchronized Verilog frequency counter and fixed-point piecewise-linear lookup table (LUT) read-out circuit.

**Author:** Yaramaddu Koushik (Roll No: 24EE01082)

---

## Overview & Key Results

Because carrier mobility decreases with temperature ($\mu \propto T^{-1.5}$), the oscillation frequency of a CMOS ring oscillator drops monotonically as it heats up. By counting oscillator edges within a crystal-referenced `0.1 ms` gate window and interpolating via a 13-point fixed-point LUT, temperature is recovered without analog circuitry (such as ADCs or bandgap references).

* **5-Stage CMOS Ring Oscillator (SPICE):** Oscillates at **688.5 MHz** at $25\text{ }^\circ\text{C}$ and slows to **511.4 MHz** at $150\text{ }^\circ\text{C}$ (a 26% drop, averaging $-0.20\%/^\circ\text{C}$).
* **Piecewise-Linear Calibration (`fit_ro_curve.py`):** A 13-entry LUT ($25\text{ }^\circ\text{C}$ to $145\text{ }^\circ\text{C}$ in $10\text{ }^\circ\text{C}$ steps) converts pulse counts to temperature within **$0.11\text{ }^\circ\text{C}$** inside its calibrated range (and **$0.26\text{ }^\circ\text{C}$** extrapolated at $150\text{ }^\circ\text{C}$), compared to $9.39\text{ }^\circ\text{C}$ worst-case error for a single linear fit.
* **Synthesizable Verilog Read-Out (`ro_counter.v`):** Uses a free-running binary counter, Gray-code clock-domain crossing (CDC), 2-FF synchronizer, and Q16 fixed-point slope arithmetic (`10 MHz` reference clock, `1000`-cycle gate window). Tracks true sensor temperature within **$0.10\text{ }^\circ\text{C}$** across all 121 test windows.
* **Sensor Placement Trade-off (Buck Converter MOSFET, 400 V $\rightarrow$ 200 V, 50 kHz):**
  * **Case-Mounted Sensor:** Estimates junction temperature ($T_j \approx T_s + P \cdot R_{\theta JC}$) within **$0.81\text{ }^\circ\text{C}$** in steady operation, but exhibits transient spikes up to **$8.15\text{ }^\circ\text{C}$** immediately after load steps due to the 2 s case thermal lag.
  * **On-Die Sensor:** Tracks junction temperature directly with **$0.101\text{ }^\circ\text{C}$** max error ($0.051\text{ }^\circ\text{C}$ RMS) across the entire 600 s load profile.

| Configuration | Sensor Max Error | Sensor RMS Error | Junction Max Error | Junction RMS Error | Junction Max Error (Excl. Step Windows) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Case-mounted sensor** | $0.099\text{ }^\circ\text{C}$ | $0.055\text{ }^\circ\text{C}$ | $8.15\text{ }^\circ\text{C}$ | $1.03\text{ }^\circ\text{C}$ | $0.81\text{ }^\circ\text{C}$ |
| **On-die sensor** | $0.101\text{ }^\circ\text{C}$ | $0.051\text{ }^\circ\text{C}$ | $0.101\text{ }^\circ\text{C}$ | $0.051\text{ }^\circ\text{C}$ | $0.101\text{ }^\circ\text{C}$ |

---

## Simulation Pipeline

The project is structured into five sequential stages where each tool generates the stimulus or calibration file for the next:

```text
[1. SPICE RO Sweep] ──(ro_sweep.txt)──> [2. Python Calibration] ──(ro_cal.json)──> [3. Electro-Thermal Model]
                                                │                                            │
                                           (ro_lut.vh)                              (ro_periods_fs.txt)
                                                │                                            │
                                                ▼                                            ▼
[5. Accuracy Check] <──(verilog_out.txt)── [4. Verilog Read-Out] <───────────────────────────┘
        ▲
        └──────────────(true_temps.csv)──────────────────────────────────────────────────────┘
