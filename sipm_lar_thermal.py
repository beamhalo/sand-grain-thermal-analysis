"""Reproducible toy thermal model: SiPM readout PCB submerged in liquid argon.

Run:  python3 sipm_lar_thermal.py [--results results/]
Deps: pip install -r requirements.txt  (CoolProp, numpy, scipy)

How to read this file, top to bottom:
  1. lar_props_*      - physical properties of liquid argon at its boiling point
  2. board_resistance - how easily heat crosses the PCB itself (laminate + vias)
  3. boiling helpers  - how heat leaves each face into the liquid (convection,
                        bubble formation threshold, maximum before film boiling)
  4. local_saturation - boiling point rises with depth under the liquid column
  5. solve_two_node   - the coupled energy balance between back and front face
  6. build_tables / sweeps / verify - tables and checks against the old summary

All quantities are SI unless noted. Fluxes are also shown in W/cm^2.
Every numeric input lives in constants.py with a source and verification status.
"""

import argparse
import csv
import math
import os

from scipy.optimize import brentq

from constants import (
    ASIC_DIE_M,
    BOARD_SIDE_NOMINAL_M,
    BOARD_THICKNESS_NOMINAL_M,
    CONTACT_ANGLE_DEG,
    FRITZ_COEFF,
    G,
    HEATSINK_FACTORS,
    HYDRO_COLUMN_M,
    K_CU,
    K_LAM_NORMAL,
    N_VIAS,
    P_ATM,
    P_BACK_W,
    SOURCES,
    SIPM_PACKAGE_MM,
    SIPM_SELF_HEATING_MW,
    SURFACES,
    T_NBP,
    VIA_DRILL_NOMINAL_M,
    VIA_PLATING_M,
    ZUBER_CONSERVATIVE,
    ZUBER_CONST,
)


def lar_props_coolprop(T=T_NBP, fluid="Argon"):
    """Liquid-argon properties at temperature T (default: normal boiling point).

    Pulled from CoolProp, which uses the reference equation of state for argon.
    The saturation-pressure slope dP/dT is obtained by nudging T slightly and
    differencing, which also gives us the Clapeyron slope dT/dP used later
    for the hydrostatic subcooling.
    """
    from CoolProp.CoolProp import PropsSI

    dT = 1e-3
    p_lo = PropsSI("P", "T", T - dT, "Q", 1, fluid)
    p_hi = PropsSI("P", "T", T + dT, "Q", 1, fluid)
    dP_dT = (p_hi - p_lo) / (2 * dT)
    return {
        "T_sat": T,
        "rho_l": PropsSI("D", "T", T, "Q", 0, fluid),
        "rho_v": PropsSI("D", "T", T, "Q", 1, fluid),
        "h_fg": PropsSI("H", "T", T, "Q", 1, fluid) - PropsSI("H", "T", T, "Q", 0, fluid),
        "sigma": PropsSI("surface_tension", "T", T, "Q", 0, fluid),
        "mu": PropsSI("V", "T", T, "Q", 0, fluid),
        "k": PropsSI("L", "T", T, "Q", 0, fluid),
        "cp": PropsSI("C", "T", T, "Q", 0, fluid),
        "Pr": PropsSI("Prandtl", "T", T, "Q", 0, fluid),
        "beta": PropsSI("isobaric_expansion_coefficient", "T", T, "Q", 0, fluid),
        "dT_dP": 1.0 / dP_dT,
        "source": "CoolProp/REFPROP",
    }


def lar_props_literature():
    """Same as CoolProp but with the BNL tabulated cp and mu.

    Used only to show how much the final numbers move when a different
    (equally reputable) property table is chosen.
    """
    p = lar_props_coolprop()
    p["cp"] = 1055.0
    p["mu"] = 270.7e-6
    p["source"] = "CoolProp + BNL tabulated cp, mu (lar.bnl.gov)"
    return p


def board_resistance(L_b, t, n_vias=N_VIAS, d_drill=VIA_DRILL_NOMINAL_M,
                     plating=VIA_PLATING_M, k_lam=K_LAM_NORMAL, k_cu=K_CU):
    """Thermal resistance of the bare board, back face to front face.

    Heat can cross the board two ways in parallel: through the fiberglass
    laminate (poor conductor) and through the copper barrels of the vias
    (good conductor). Each path gets a resistance R = thickness/(k * area);
    parallel resistors combine as 1/R = 1/R1 + 1/R2. The via barrel is an
    annulus: outer drill diameter minus the unplated core.
    """
    A = L_b ** 2
    R_lam = t / (k_lam * A)
    A_via = math.pi / 4 * (d_drill ** 2 - (d_drill - 2 * plating) ** 2)
    R_vias = t / (k_cu * n_vias * A_via)
    R_board = 1.0 / (1.0 / R_lam + 1.0 / R_vias)
    return {
        "A": A, "R_lam": R_lam, "R_vias": R_vias, "R_board": R_board,
        "k_eff": t / (R_board * A), "A_via": A_via,
    }


def h_natural_convection(dT, L, P):
    """Heat-transfer coefficient of still liquid around a warm vertical plate.

    Churchill-Chu correlation: compares buoyancy (hot liquid rises) with
    viscosity and thermal diffusion via the Rayleigh number Ra; below Ra=1e9
    the boundary layer is smooth, above it is turbulent. Returns h and Ra.
    """
    nu = P["mu"] / P["rho_l"]
    alpha = P["k"] / (P["rho_l"] * P["cp"])
    Ra = G * P["beta"] * dT * L ** 3 / (nu * alpha)
    f = (0.492 / P["Pr"]) ** (9.0 / 16.0)
    if Ra < 1e9:
        Nu = 0.68 + 0.670 * Ra ** 0.25 / (1 + f) ** (4.0 / 9.0)
    else:
        Nu = (0.825 + 0.387 * Ra ** (1.0 / 6.0) / (1 + f) ** (8.0 / 27.0)) ** 2
    return P["k"] / L * Nu, Ra


def q_rohsenow(dT, P, C_sf):
    """Nucleate-boiling heat flux (W/m^2) at wall superheat dT.

    Rohsenow's correlation: bubbles carry away latent heat; flux grows as
    dT^3. C_sf is a surface/fluid fitting factor (rough surfaces boil earlier
    and harder, i.e. smaller C_sf).
    """
    return (P["mu"] * P["h_fg"] * math.sqrt(G * (P["rho_l"] - P["rho_v"]) / P["sigma"])
            * (P["cp"] * dT / (C_sf * P["h_fg"] * P["Pr"])) ** 3)


def dT_onb(r_c, P):
    """Superheat at which bubbles first start (onset of nucleate boiling).

    A cavity of radius r_c activates when the liquid-vapor pressure difference
    across its meniscus balances surface tension: dT_ONB = 2*sigma*T/(rho_v*h_fg*r_c).
    Smaller cavities need more superheat.
    """
    return 2 * P["sigma"] * P["T_sat"] / (P["rho_v"] * P["h_fg"] * r_c)


def q_chf(P, const=ZUBER_CONST):
    """Critical heat flux (W/m^2): the most heat boiling can carry per area.

    Zuber's model: at CHF the vapor can no longer escape and a stable vapor
    film forms (bad for us). The conservative variant uses a smaller constant.
    """
    return const * math.sqrt(P["rho_v"]) * P["h_fg"] * (P["sigma"] * G * (P["rho_l"] - P["rho_v"])) ** 0.25


def fritz_diameter(theta_deg, P):
    """Bubble diameter at departure (m), Fritz formula, contact angle in degrees."""
    return FRITZ_COEFF * theta_deg * math.sqrt(P["sigma"] / (G * (P["rho_l"] - P["rho_v"])))


def surface_onb(surf, P):
    """ONB superheat for a named surface treatment."""
    if "onb_fixed" in surf:
        return surf["onb_fixed"]
    return dT_onb(surf["r_c"], P)


def q_face(dT, L, P, surf):
    """Total heat flux leaving one face at superheat dT (W/m^2).

    Whichever mechanism carries more heat wins: plain convection, or
    nucleate boiling once the surface is hot enough to activate its cavities.
    """
    h, _ = h_natural_convection(max(dT, 1e-9), L, P)
    q_nc = h * dT
    q_nb = q_rohsenow(dT, P, surf["C_sf"]) if dT > surface_onb(surf, P) else 0.0
    return max(q_nc, q_nb)


def local_saturation(depth_m, P):
    """Boiling point at the bottom of a liquid-argon column of given depth.

    Pressure grows with depth (rho*g*h); via the Clapeyron slope dT/dP the
    local boiling point rises, so the liquid there is subcooled relative to
    the surface.
    """
    dP = P["rho_l"] * G * depth_m
    dT = dP * P["dT_dP"]
    return {"P_abs": P_ATM + dP, "T_sat_local": P["T_sat"] + dT, "subcooling": dT, "dP": dP}


def solve_two_node(P_total, L_b, R_board, f_hs, surf_front, surf_back, P):
    """Coupled two-node energy balance for the whole board.

    Node B = back (ASIC) face, node F = front (SiPM) face, both sitting in the
    same liquid. The 20 W generated on the back either (a) leaves directly
    into the liquid through the back face (area f_hs times the board area,
    the "heatsink factor"), or (b) conducts through the board to the front
    face and leaves there. The second path is exactly the heat that would
    make bubbles on the SiPM side, so we solve for the front temperature that
    makes the energy balance close. brentq finds that temperature numerically.
    """
    A = L_b ** 2
    A_b = f_hs * A

    def resid(dT_F):
        Q_F = q_face(dT_F, L_b, P, surf_front) * A
        dT_B = dT_F + Q_F * R_board
        return q_face(dT_B, L_b, P, surf_back) * A_b + Q_F - P_total

    dT_F = brentq(resid, 1e-6, 100.0, xtol=1e-10)
    Q_F = q_face(dT_F, L_b, P, surf_front) * A
    dT_B = dT_F + Q_F * R_board
    Q_B = P_total - Q_F
    return {
        "dT_F": dT_F, "dT_B": dT_B, "Q_F": Q_F, "Q_B": Q_B,
        "q_F": Q_F / A, "q_B": Q_B / A_b, "T_F": P["T_sat"] + dT_F, "T_B": P["T_sat"] + dT_B,
    }


def sipm_self_power_dt(p_mw, pkg_side=SIPM_PACKAGE_MM[0] * 1e-3,
                       R_board=0.104, A_board=BOARD_SIDE_NOMINAL_M ** 2):
    """Temperature rise if one SiPM package dissipated p_mw through the board.

    At 87 K the self-heating is taken as zero (dark-current power is a
    room-temperature figure and the photon rate in LAr is small), so the
    model passes SIPM_SELF_HEATING_MW = 0 here and this returns 0.
    """
    return p_mw * 1e-3 * R_board * A_board / pkg_side ** 2


def fmt(x, sig=4):
    return f"{x:.{sig}g}"


def build_tables(P):
    """Static tables: board geometry sweep, boiling curve, ONB, CHF, hydrostatics."""
    rows = {}
    rows["board_nominal"] = board_resistance(BOARD_SIDE_NOMINAL_M, BOARD_THICKNESS_NOMINAL_M)
    geom = []
    for L_b in (0.120, 0.150, 0.200):
        for t in (1.0e-3, 1.6e-3, 2.4e-3):
            for d in (0.15e-3, 0.20e-3, 0.25e-3, 0.30e-3, 0.40e-3):
                r = board_resistance(L_b, t, d_drill=d)
                geom.append((L_b * 1e3, t * 1e3, d * 1e3, r["R_board"], r["k_eff"],
                             P_BACK_W * r["R_board"]))
    rows["board_geom"] = geom
    boil = []
    for dT in (0.1, 0.25, 0.5, 1, 2, 3, 5, 10):
        h, Ra = h_natural_convection(dT, 0.15, P)
        boil.append((dT, h, q_rohsenow(dT, P, SURFACES["rough"]["C_sf"]) / 1e4, h * dT / 1e4))
    rows["boiling_curve"] = boil
    onb = []
    for name in ("polished", "smooth", "rough"):
        d = dT_onb(SURFACES[name]["r_c"], P)
        onb.append((name, SURFACES[name]["r_c"] * 1e6, d,
                    q_rohsenow(d, P, SURFACES[name]["C_sf"]) / 1e4))
    rows["onb"] = onb
    rows["chf"] = q_chf(P) / 1e4
    rows["chf_conservative"] = q_chf(P, ZUBER_CONSERVATIVE) / 1e4
    rows["fritz"] = (fritz_diameter(CONTACT_ANGLE_DEG[0], P) * 1e3,
                     fritz_diameter(CONTACT_ANGLE_DEG[1], P) * 1e3)
    rows["vapor"] = (P_BACK_W / P["h_fg"], P_BACK_W / P["h_fg"] / P["rho_v"] * 1e3)
    rows["hydro"] = {str(d): local_saturation(d, P) for d in (0.0, 1.0, HYDRO_COLUMN_M)}
    return rows


def sweeps(P):
    """Two-node solution for three board configs at three depths, plus a
    heatsink-area sweep on the nominal board."""
    configs = {
        "C1 nominal 150/1.6/0.30": dict(L_b=0.150, t=1.6e-3, d=0.30e-3, f_hs=1,
                                       front="rough", back="rough"),
        "C2 rec. 150/2.4/0.2 4x hs": dict(L_b=0.150, t=2.4e-3, d=0.20e-3, f_hs=4,
                                          front="rough", back="enhanced"),
        "C3 rec. 150/2.4/0.25 8x hs": dict(L_b=0.150, t=2.4e-3, d=0.25e-3, f_hs=8,
                                           front="passivated", back="enhanced"),
    }
    out = {}
    for cname, c in configs.items():
        R = board_resistance(c["L_b"], c["t"], d_drill=c["d"])["R_board"]
        per_depth = {}
        for depth in (0.0, 1.0, HYDRO_COLUMN_M):
            P_d = dict(P)
            P_d["T_sat"] = local_saturation(depth, P)["T_sat_local"]
            per_depth[depth] = solve_two_node(P_BACK_W, c["L_b"], R, c["f_hs"],
                                              SURFACES[c["front"]], SURFACES[c["back"]], P_d)
        out[cname] = {"R_board": R, "depths": per_depth}
    hs = []
    R = board_resistance(BOARD_SIDE_NOMINAL_M, BOARD_THICKNESS_NOMINAL_M)["R_board"]
    for f in HEATSINK_FACTORS:
        s = solve_two_node(P_BACK_W, BOARD_SIDE_NOMINAL_M, R, f,
                           SURFACES["rough"], SURFACES["rough"], P)
        hs.append((f, s["q_F"] / 1e4, s["dT_F"], s["dT_B"], s["Q_F"]))
    out["heatsink_sweep"] = hs
    return out


def verify(P, tables):
    """Check the recomputed model against each headline number of the original
    analysis summary; returns OK / NOTE / DEVIATION per quantity."""
    R = tables["board_nominal"]
    s_nom = solve_two_node(P_BACK_W, BOARD_SIDE_NOMINAL_M, R["R_board"], 1,
                           SURFACES["rough"], SURFACES["rough"], P)
    lit = lar_props_literature()
    s_lit = solve_two_node(P_BACK_W, BOARD_SIDE_NOMINAL_M, R["R_board"], 1,
                           SURFACES["rough"], SURFACES["rough"], lit)
    h1, Ra1 = h_natural_convection(1.0, 0.15, P)
    rows = [
        ("R_board nominal 150/1.6/0.30 mm [K/W]", 0.104, R["R_board"], 0.03),
        ("k_eff nominal [W/mK]", 0.69, R["k_eff"], 0.03),
        ("dT if all 20 W crossed [K]", 2.1, P_BACK_W * R["R_board"], 0.03),
        ("Rohsenow q(1 K) [W/cm^2]", 0.11, q_rohsenow(1, P, 0.01) / 1e4, 0.20),
        ("Rohsenow q(2 K) [W/cm^2]", 0.87, q_rohsenow(2, P, 0.01) / 1e4, 0.20),
        ("Rohsenow q(3 K) [W/cm^2]", 2.9, q_rohsenow(3, P, 0.01) / 1e4, 0.20),
        ("Rohsenow q(5 K) [W/cm^2]", 13.6, q_rohsenow(5, P, 0.01) / 1e4, 0.20),
        ("ONB r_c=10um [K]", 0.24, dT_onb(10e-6, P), 0.05),
        ("ONB r_c=2um [K]", 1.18, dT_onb(2e-6, P), 0.05),
        ("ONB r_c=1um [K]", 2.35, dT_onb(1e-6, P), 0.05),
        ("CHF Zuber 0.131 [W/cm^2]", 18.3, tables["chf"], 0.05),
        ("CHF conservative 0.09 [W/cm^2]", 12.6, tables["chf_conservative"], 0.05),
        ("dT/dP Clapeyron [1e-5 K/Pa]", 9.34, P["dT_dP"] * 1e5, 0.02),
        ("subcooling at 2 m [K]", 2.56, tables["hydro"]["2.0"]["subcooling"], 0.02),
        ("T_sat local at 2 m [K]", 89.86, tables["hydro"]["2.0"]["T_sat_local"], 0.01),
        ("P_local at 2 m [bar abs]", 1.287, tables["hydro"]["2.0"]["P_abs"] / 1e5, 0.01),
        ("vapor mass rate 20 W [1e-4 kg/s]", 1.24, tables["vapor"][0] * 1e4, 0.02),
        ("vapor volume rate 20 W [L/s]", 0.021, tables["vapor"][1], 0.05),
        ("Fritz D_d 5-40 deg [mm]", (0.1, 0.8), tables["fritz"], 0.25),
        ("h natural conv. 1 K, L=0.15 m [W/m^2K]", 16, h1, 0.10),
        ("two-node dT_B nominal [K]", 0.88, s_nom["dT_B"], 0.10),
        ("two-node Q_F nominal [W]", 3.45, s_nom["Q_F"], 0.10),
        ("two-node q_F nominal [W/cm^2]", 0.015, s_nom["q_F"] / 1e4, 0.15),
        ("two-node dT_F nominal [K]", 0.52, s_nom["dT_F"], 0.10),
        ("two-node dT_F w/ BNL cp=1055 [K]", 0.52, s_lit["dT_F"], 0.05),
        ("two-node Q_F w/ BNL cp=1055 [W]", 3.45, s_lit["Q_F"], 0.05),
        ("ASIC 12 W on 12 mm die dT [K]", 3.3,
         (12 / (ASIC_DIE_M ** 2) / q_rohsenow(1, P, 0.01)) ** (1 / 3), 0.15),
        ("SiPM self-heating at 87 K, dT [mK]", 0,
         sipm_self_power_dt(SIPM_SELF_HEATING_MW) * 1e3, 0.10),
    ]
    out = []
    for name, claimed, got, tol in rows:
        if isinstance(claimed, tuple):
            ok = got[0] <= claimed[1] and got[1] >= claimed[0]
            status = "OK" if ok else "DEVIATION"
        else:
            dev = abs(got - claimed) / max(abs(claimed), 1e-12)
            status = "OK" if dev <= tol else ("NOTE" if dev <= 2 * tol else "DEVIATION")
        out.append({"quantity": name, "claimed": claimed, "recomputed": got, "status": status})
    return out, s_nom, s_lit, h1, Ra1


def plot_results(results_dir, P, tables, sweeps_out):
    """Draw the main figures with matplotlib (Agg backend, no display needed).

    Saves PNGs into the results directory:
      fig_boiling_curve.png  - heat flux vs superheat: convection vs boiling,
                               ONB points and the CHF ceiling
      fig_board.png          - board resistance / effective k vs via diameter
      fig_two_node.png       - front and back superheat per config and depth
      fig_heatsink.png       - front flux and superheat vs heatsink area factor
      fig_hydro.png          - local boiling point vs depth of the LAr column
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    os.makedirs(results_dir, exist_ok=True)
    dT = np.logspace(-2, 1.2, 200)
    q_nc = np.array([h_natural_convection(x, 0.15, P)[0] * x for x in dT]) / 1e4
    q_nb = np.array([q_rohsenow(x, P, SURFACES["rough"]["C_sf"]) for x in dT]) / 1e4

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.loglog(dT, q_nc, label="natural convection (no bubbles)")
    ax.loglog(dT, q_nb, label="nucleate boiling (Rohsenow, C_sf=0.01)")
    for name, color in (("rough", "C3"), ("smooth", "C2"), ("polished", "C1")):
        d = dT_onb(SURFACES[name]["r_c"], P)
        ax.plot(d, q_rohsenow(d, P, 0.01) / 1e4, "o", color=color,
                label=f"ONB {name} (r_c={SURFACES[name]['r_c']*1e6:g} um, {d:.2f} K)")
    ax.axhline(tables["chf"], color="red", ls="--", label=f"CHF = {tables['chf']:.1f} W/cm$^2$")
    ax.set_xlabel("wall superheat above local saturation  $\\Delta T$ [K]")
    ax.set_ylabel("heat flux  q [W/cm$^2$]")
    ax.set_title("LAr at NBP: how heat leaves a surface")
    ax.legend(fontsize=8)
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig_boiling_curve.png"), dpi=150)
    plt.close(fig)

    geom = tables["board_geom"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for t_mm, color in ((1.0, "C0"), (1.6, "C1"), (2.4, "C2")):
        rows = [g for g in geom if abs(g[1] - t_mm) < 1e-9 and abs(g[0] - 150.0) < 1e-9]
        d = [g[2] for g in rows]
        axes[0].plot(d, [g[3] for g in rows], "o-", color=color, label=f"t = {t_mm} mm")
        axes[1].plot(d, [g[4] for g in rows], "o-", color=color, label=f"t = {t_mm} mm")
    axes[0].set_xlabel("via drill diameter [mm]")
    axes[0].set_ylabel("R_board [K/W]")
    axes[0].set_title("through-board resistance (150 mm board)")
    axes[1].set_xlabel("via drill diameter [mm]")
    axes[1].set_ylabel("k_eff [W/mK]")
    axes[1].set_title("effective through-board conductivity")
    for a in axes:
        a.legend(fontsize=8)
        a.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig_board.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    labels, dF, dB = [], [], []
    for cname, c in sweeps_out.items():
        if cname == "heatsink_sweep":
            continue
        for depth, s in c["depths"].items():
            labels.append(f"{cname.split(' ')[0]}\n{depth:g} m")
            dF.append(s["dT_F"])
            dB.append(s["dT_B"])
    x = np.arange(len(labels))
    ax.bar(x - 0.2, dF, 0.4, label="front (SiPM) superheat", color="C0")
    ax.bar(x + 0.2, dB, 0.4, label="back (ASIC) superheat", color="C3")
    ax.axhline(dT_onb(SURFACES["rough"]["r_c"], P), color="C3", ls="--",
               label=f"ONB rough = {dT_onb(SURFACES['rough']['r_c'], P):.2f} K")
    ax.axhline(dT_onb(SURFACES["smooth"]["r_c"], P), color="C2", ls=":",
               label=f"ONB smooth = {dT_onb(SURFACES['smooth']['r_c'], P):.2f} K")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("superheat above local T_sat [K]")
    ax.set_title("two-node model: face superheats by config and depth")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig_two_node.png"), dpi=150)
    plt.close(fig)

    hs = sweeps_out["heatsink_sweep"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    f = [h[0] for h in hs]
    ax.plot(f, [h[1] for h in hs], "o-", label="front flux q_F [W/cm$^2$]")
    ax.set_xlabel("heatsink area factor f_hs [x board area]")
    ax.set_ylabel("q_F [W/cm$^2$]", color="C0")
    ax2 = ax.twinx()
    ax2.plot(f, [h[2] for h in hs], "s--", color="C3", label="front superheat dT_F [K]")
    ax2.axhline(dT_onb(SURFACES["rough"]["r_c"], P), color="gray", ls=":",
                label=f"ONB rough = {dT_onb(SURFACES['rough']['r_c'], P):.2f} K")
    ax2.set_ylabel("dT_F [K]", color="C3")
    ax.set_title("heatsink sweep (nominal board, both faces rough)")
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [l.get_label() for l in lines], fontsize=8, loc="upper right")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig_heatsink.png"), dpi=150)
    plt.close(fig)

    depths = sorted(float(d) for d in tables["hydro"])
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(depths, [tables["hydro"][str(d)]["T_sat_local"] for d in depths], "o-")
    ax.set_xlabel("depth below LAr surface [m]")
    ax.set_ylabel("local saturation temperature [K]")
    ax.set_title(f"hydrostatic head: subcooling = {tables['hydro']['2.0']['subcooling']:.2f} K at 2 m")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig_hydro.png"), dpi=150)
    plt.close(fig)


def write_results(results_dir, P, tables, sweeps_out, verification):
    """Write all tables as CSV/MD into the results directory."""
    os.makedirs(results_dir, exist_ok=True)
    with open(os.path.join(results_dir, "board_geometry.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["L_b_mm", "t_mm", "via_d_mm", "R_board_K_per_W", "k_eff_W_per_mK", "dT_at_20W_K"])
        w.writerows(tables["board_geom"])
    with open(os.path.join(results_dir, "boiling_curve.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dT_K", "h_nc_W_per_m2K", "q_rohsenow_W_per_cm2", "q_nc_W_per_cm2"])
        w.writerows(tables["boiling_curve"])
    with open(os.path.join(results_dir, "verification.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["quantity", "summary_value", "recomputed", "status"])
        for r in verification:
            w.writerow([r["quantity"], r["claimed"], r["recomputed"], r["status"]])
    with open(os.path.join(results_dir, "sources.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "value", "unit", "source", "status"])
        w.writerows(SOURCES)
    lines = ["# Recomputed results (regenerate with `python3 sipm_lar_thermal.py`)", ""]
    lines.append("## LAr properties at NBP (CoolProp)")
    for k in ("rho_l", "rho_v", "h_fg", "sigma", "mu", "k", "cp", "Pr", "beta", "dT_dP"):
        lines.append(f"- {k} = {fmt(P[k])}")
    lines.append("")
    lines.append("## Nominal board 150 mm / 1.6 mm / 0.30 mm vias")
    b = tables["board_nominal"]
    lines.append(f"- R_board = {fmt(b['R_board'])} K/W, k_eff = {fmt(b['k_eff'])} W/mK, "
                 f"dT(20 W) = {fmt(P_BACK_W * b['R_board'])} K")
    lines.append("")
    lines.append("## Two-node solution per config and depth")
    for cname, c in sweeps_out.items():
        if cname == "heatsink_sweep":
            continue
        lines.append(f"### {cname} (R_board = {fmt(c['R_board'])} K/W)")
        lines.append("| depth [m] | dT_F [K] | dT_B [K] | Q_F [W] | q_F [W/cm^2] |")
        lines.append("|---|---|---|---|---|")
        for d, s in c["depths"].items():
            lines.append(f"| {d} | {fmt(s['dT_F'])} | {fmt(s['dT_B'])} | {fmt(s['Q_F'])} | {fmt(s['q_F'] / 1e4)} |")
        lines.append("")
    lines.append("## Heatsink sweep (nominal board, both faces rough)")
    lines.append("| f_hs | q_F [W/cm^2] | dT_F [K] | dT_B [K] | Q_F [W] |")
    lines.append("|---|---|---|---|---|")
    for f_, q, dF, dB, QF in sweeps_out["heatsink_sweep"]:
        lines.append(f"| {f_} | {fmt(q)} | {fmt(dF)} | {fmt(dB)} | {fmt(QF)} |")
    lines.append("")
    lines.append("## Verification vs summary")
    lines.append("| quantity | summary | recomputed | status |")
    lines.append("|---|---|---|---|")
    for r in verification:
        lines.append(f"| {r['quantity']} | {r['claimed']} | {r['recomputed']} | {r['status']} |")
    with open(os.path.join(results_dir, "summary.md"), "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    args = ap.parse_args()

    P = lar_props_coolprop()
    print("LAr properties at NBP (CoolProp):")
    for k in ("rho_l", "rho_v", "h_fg", "sigma", "mu", "k", "cp", "Pr", "beta", "dT_dP"):
        print(f"  {k:8s} = {fmt(P[k])}")

    tables = build_tables(P)
    sw = sweeps(P)
    verification, s_nom, s_lit, h1, Ra1 = verify(P, tables)

    print("\nNominal board:", {k: fmt(v) for k, v in tables["board_nominal"].items() if k != "A_via"})
    print("CHF [W/cm^2]:", fmt(tables["chf"]), " conservative:", fmt(tables["chf_conservative"]))
    print("Fritz D_d(5..40 deg) [mm]:", [fmt(x) for x in tables["fritz"]])
    print("h_NC(1 K, L=0.15 m) =", fmt(h1), "W/m^2K  (Ra =", fmt(Ra1), ")")
    print("two-node nominal: dT_F =", fmt(s_nom["dT_F"]), "K, dT_B =", fmt(s_nom["dT_B"]),
          "K, Q_F =", fmt(s_nom["Q_F"]), "W, q_F =", fmt(s_nom["q_F"] / 1e4), "W/cm^2")
    print("two-node with BNL cp=1055: dT_F =", fmt(s_lit["dT_F"]), "K, Q_F =", fmt(s_lit["Q_F"]), "W")
    print("\nVerification vs summary:")
    for r in verification:
        c = r["claimed"]
        g = r["recomputed"]
        cs = f"{c[0]:.3g}-{c[1]:.3g}" if isinstance(c, tuple) else fmt(c)
        gs = f"{g[0]:.3g}-{g[1]:.3g}" if isinstance(g, tuple) else fmt(g)
        print(f"  [{r['status']:9s}] {r['quantity']:45s} summary={cs:>10s} recomputed={gs}")

    write_results(args.results, P, tables, sw, verification)
    plot_results(args.results, P, tables, sw)
    print(f"\nWrote CSV/MD tables and PNG figures to {args.results}/")


if __name__ == "__main__":
    main()
