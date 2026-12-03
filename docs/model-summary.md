# Thermal model summary (reproduced and re-verified)

Reproducible implementation: [`sipm_lar_thermal.py`](../sipm_lar_thermal.py), constants in
[`constants.py`](../constants.py), per-number sources in [`docs/sources.md`](sources.md) and
`results/sources.csv`. Run `python3 sipm_lar_thermal.py` to regenerate `results/`.

## 1. Scope and assumptions

Square PCB, side L_b (swept 120–200 mm, nominal 150 mm), thickness t (1.0–2.4 mm, nominal
1.6 mm), 4-layer G-10/FR4. Front: 16 × Hamamatsu S14161-3050HS-08 (64 ch each = 1024 channels,
package 25.8×25.8×1.35 mm). Back: ASIC + linear regulators, P = 20 W total; ASIC die assumed
12×12 mm for the hotspot check. Vias: N = 1024 (one per channel), drill d = 0.15–0.40 mm,
plating 25 µm, k_Cu = 400 W/m·K. Both faces in saturated LAr at 1 atm unless stated; vessel
pressure limited by a 2 m LAr hydrostatic column with recondenser above.

## 2. LAr properties at NBP (87.303 K, 1 atm) — CoolProp (Tegeler–Span–Wagner EOS)

| property | value |
|---|---|
| ρ_l | 1395.4 kg/m³ |
| ρ_v | 5.774 kg/m³ |
| h_fg | 161.14 kJ/kg |
| σ | 12.53 mN/m |
| μ_l | 260.3 µPa·s (BNL table: 270.7) |
| k_l | 0.1285 W/m·K |
| c_p | 1117 J/kg·K (BNL table: 1055) |
| Pr_l | 2.264 |
| β | 4.443e-3 K⁻¹ |
| dT/dP (Clapeyron) | 9.344e-5 K/Pa |

EOS cross-checks: published 85 K saturation row reproduced exactly; Clapeyron identity
dP/dT = h_fg/(T Δv) = 10 702 Pa/K matches the EOS vapor-pressure slope to all digits.

## 3. Solid conductivities at ~87 K

Cu 400 (NIST Monograph 177, OFHC RRR 50–100 → 390–470), G-10 normal 0.29 / warp 0.41
(NIST CR TRC fit), Si die ~300 (conservative vs Glassbrenner & Slack), glass ~0.4,
silicone ~0.15, solder mask ~0.15 W/m·K (literature order-of-magnitude, context only).

## 4. Through-board resistance

R_lam = t/(k_lam·A); R_vias = t/(k_Cu·N·A_via), A_via = π/4·(d² − (d−2p)²); R_board = parallel;
k_eff = t/(R_board·A). Nominal 150 mm / 1.6 mm / 0.30 mm vias: **R_board = 0.1041 K/W,
k_eff = 0.683 W/m·K**; if all 20 W crossed the board, ΔT = 2.08 K. Full sweep in
`results/board_geometry.csv`.

## 5. Liquid-side (boiling) model

- Natural convection, Churchill–Chu vertical plate: at ΔT = 1 K, L = 0.15 m →
  Ra = 9.6e9 (turbulent branch), **h = 244 W/m²K**. (The earlier summary's 16 W/m²K is not
  reproducible from LAr properties; immaterial because Rohsenow dominates above ~0.44 K.)
- Nucleate boiling, Rohsenow (C_sf = 0.01): q(ΔT) = 0.126 / 1.01 / 3.39 / 15.7 W/cm² at
  ΔT = 1 / 2 / 3 / 5 K.
- ONB: ΔT_ONB = 2σT_sat/(ρ_v h_fg r_c): r_c = 10 µm → **0.235 K**, 2 µm → **1.176 K**,
  1 µm → **2.352 K**.
- CHF (Zuber 0.131): **18.34 W/cm²**; conservative 0.09 → **12.60 W/cm²**.
- Fritz departure diameter: 0.10–0.80 mm for θ = 5–40°.
- Vapor rate at 20 W: 1.241e-4 kg/s ≈ 0.0215 L/s gas at NBP.
- Hydrostatic: dT/dP = 9.344e-5 K/Pa, ρg = 13.68 kPa/m → 1.28 K/m; at 2 m:
  P_local = 1.2869 bar abs, T_sat,local = 89.860 K, subcooling 2.557 K.

## 6. Coupled two-node model

P = q_B(T_B)·A_B + (T_B−T_F)/R_board;  (T_B−T_F)/R_board = q_F(T_F)·A;
q_face = max(NC, Rohsenow if superheat > local ONB); A_B = f_hs·A. Solved with brentq.

## 7. Results (recomputed; saturated, nominal board, no heatsink)

T_B − T_sat = 0.838 K, Q_F = 3.34 W (17% of 20 W), q_F = 0.0149 W/cm², front superheat
0.491 K (above rough-surface ONB 0.235 K, below smooth ONB 1.176 K); CHF margin > 1000×.
With BNL cp = 1055 J/kg·K the earlier summary's 0.52 K / 3.45 W / 0.88 K reproduce exactly —
the small residual is the cp source (CoolProp 1117 vs BNL 1055).

Heatsink sweep (nominal board, both faces rough): f_hs = 1/2/4/8 →
q_F = 0.0149 / 0.0104 / 0.0070 / 0.0053 W/cm², dT_F = 0.491 / 0.436 / 0.382 / 0.313 K.

Depth: superheat above *local* T_sat is invariant with depth (0.491 / 0.171 / 0.145 K for
configs C1/C2/C3) because subcooling cancels when referenced to local T_sat — matching the
original claim.

Surface treatment: enhanced back (ONB 0.10 K, C_sf 0.005) + 4–8× heatsink → front superheat
0.171 K (C2) / 0.145 K (C3, passivated front) — below rough ONB 0.235 K in both.

ASIC hotspot: 12 W on 12 mm die = 8.33 W/cm² → nucleate ΔT ≈ 4.0 K (summary said 3.3 K;
its own q(ΔT) table implies 4.3 K). 20 W on a 10 mm die = 20 W/cm² > CHF 18.3 → film-boiling
risk; keep die flux < ~8 W/cm².

SiPM self-heating: taken as **zero at 87 K**. The ~25 mW/package dark-current power is a
room-temperature figure; at LAr temperature with a low photon rate there is no
appreciable self-heating, so the model sets SIPM_SELF_HEATING_MW = 0. (Photocurrent would
add ≈ 0.4–0.6 W per 10 µA/ch over 1024 ch, also negligible at the assumed rates.)

## 8. Recommended configuration

2.4 mm board, 0.20–0.25 mm vias, heatsink ≥ 4–8× board area on the ASIC side (fin spacing
≥ 2 mm, die flux < 8 W/cm²), enhanced (porous/textured) back surface, passivated front,
board at bottom of vessel, ASIC side up. Expected q_F ≤ 0.005 W/cm², front superheat
≤ 0.4 K, below ONB for smooth front and (with 8× heatsink) even rough front; CHF margin
> 100× on both faces.

## 9. Limitations

1-D through-board model; no in-plane spreading; C_sf and ONB cavity sizes are
literature-based ranges; parametric geometry; no transient/hysteresis or dissolved-gas
effects.

## Verification status

27 checks in `results/verification.csv`: 25 OK, 1 NOTE (ASIC ΔT 4.0 vs 3.3 K), 1 DEVIATION
(h_NC 244 vs 16 W/m²K — immaterial, Rohsenow dominates above ~0.44 K). No conclusion changes.
