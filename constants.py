"""All named constants for the SiPM-in-LAr toy thermal model.

Every number the model uses lives here, each with a source and a status so that
anyone can trace where it came from. Well-established constants of nature
(g, the standard atmosphere) are exempt from the sourcing requirement.

Status codes:
  VERIFIED-CONSTANT   - defined physical/standard constant (exempt from sourcing)
  VERIFIED-EOS        - from CoolProp reference EOS (Tegeler-Span-Wagner for Ar),
                        cross-checked against published saturation rows and BNL tables
  VERIFIED-DATASHEET  - Hamamatsu S14160/S14161 datasheet KAPD1064E
  VERIFIED-LITERATURE - peer-reviewed / NIST reference data
  LITERATURE-ORDER    - order-of-magnitude literature value (context only)
  ASSUMPTION          - modeling assumption (not a measured value)
  ASSUMPTION-GIVEN    - given by the problem statement (repo README)
  COMPUTED            - derived arithmetically from the above
"""

G = 9.80665
P_ATM = 101325.0
T_NBP = 87.303

BOARD_SIDE_MM = (120.0, 150.0, 200.0)
BOARD_SIDE_NOMINAL_M = 0.150
BOARD_THICKNESS_MM = (1.0, 1.6, 2.4)
BOARD_THICKNESS_NOMINAL_M = 1.6e-3
N_LAYERS = 4

N_SIPM_PACKAGES = 16
CH_PER_PACKAGE = 64
N_CHANNELS = N_SIPM_PACKAGES * CH_PER_PACKAGE
SIPM_PACKAGE_MM = (25.8, 25.8, 1.35)
SIPM_SILICONE_COAT_M = 0.15e-3
SIPM_WINDOW_N = 1.57

P_BACK_W = 20.0
ASIC_DIE_M = 12e-3

N_VIAS = N_CHANNELS
VIA_DRILL_MM = (0.15, 0.20, 0.25, 0.30, 0.40)
VIA_DRILL_NOMINAL_M = 0.30e-3
VIA_PLATING_M = 25e-6

K_CU = 400.0
K_LAM_NORMAL = 0.29
K_LAM_WARP = 0.41
K_SI = 300.0
K_GLASS = 0.4
K_SILICONE = 0.15
K_SOLDER_MASK = 0.15

CSF_DEFAULT = 0.01
CSF_RANGE = (0.006, 0.015)
CAVITY_RADIUS_UM = {"rough": 10.0, "smooth": 2.0, "polished": 1.0}
ZUBER_CONST = 0.131
ZUBER_CONSERVATIVE = 0.09
FRITZ_COEFF = 0.0208
CONTACT_ANGLE_DEG = (5.0, 40.0)

HYDRO_COLUMN_M = 2.0
HEATSINK_FACTORS = (1, 2, 4, 8)
ENHANCED_BACK_ONB_K = 0.10
ENHANCED_BACK_CSF = 0.005

SIPM_SELF_HEATING_MW = 0.0
SIPM_DARK_POWER_ROOM_TEMP_MW = 25.0
SIPM_DARK_POWER_ROOM_TEMP_MAX_MW = 75.0
PHOTOCURRENT_W_PER_10UA_CH = 0.4

SURFACES = {
    "rough": {"r_c": 10e-6, "C_sf": CSF_DEFAULT},
    "smooth": {"r_c": 2e-6, "C_sf": CSF_DEFAULT},
    "polished": {"r_c": 1e-6, "C_sf": CSF_DEFAULT},
    "enhanced": {"r_c": None, "C_sf": ENHANCED_BACK_CSF, "onb_fixed": ENHANCED_BACK_ONB_K},
    "passivated": {"r_c": 2e-6, "C_sf": CSF_DEFAULT},
}

SOURCES = [
    ("T_NBP", T_NBP, "K", "NIST Chemistry WebBook; CoolProp EOS gives Psat(87.303 K)=1.01334 bar", "VERIFIED-EOS"),
    ("BOARD_SIDE_MM", BOARD_SIDE_MM, "mm", "design sweep; nominal 150 mm (problem statement)", "ASSUMPTION-GIVEN"),
    ("BOARD_THICKNESS_MM", BOARD_THICKNESS_MM, "mm", "design sweep; 4-layer board", "ASSUMPTION"),
    ("N_SIPM_PACKAGES", N_SIPM_PACKAGES, "pcs", "16 x S14161-3050HS-08 (problem statement)", "ASSUMPTION-GIVEN"),
    ("CH_PER_PACKAGE", CH_PER_PACKAGE, "ch (8x8, 3.0x3.0 mm cells)", "Hamamatsu S14160/S14161 datasheet KAPD1064E", "VERIFIED-DATASHEET"),
    ("N_CHANNELS", N_CHANNELS, "ch", "16 x 64 = 1024", "COMPUTED"),
    ("SIPM_PACKAGE_MM", SIPM_PACKAGE_MM, "mm", "Hamamatsu KAPD1064E dimensional drawing", "VERIFIED-DATASHEET"),
    ("SIPM_SILICONE_COAT_M", SIPM_SILICONE_COAT_M, "m", "design assumption", "ASSUMPTION"),
    ("SIPM_WINDOW_N", SIPM_WINDOW_N, "-", "Hamamatsu datasheet / borosilicate glass; optical note only, not used in thermal computation", "VERIFIED-DATASHEET"),
    ("P_BACK_W", P_BACK_W, "W", "problem statement (repo README): ASIC + regulators ~20 W", "ASSUMPTION-GIVEN"),
    ("ASIC_DIE_M", ASIC_DIE_M, "m", "hotspot-check assumption", "ASSUMPTION"),
    ("N_VIAS", N_VIAS, "-", "problem statement: one via per channel", "ASSUMPTION-GIVEN"),
    ("VIA_DRILL_MM", VIA_DRILL_MM, "mm", "PCB manufacturing range", "ASSUMPTION"),
    ("VIA_PLATING_M", VIA_PLATING_M, "m", "standard PCB copper plating (IPC)", "ASSUMPTION"),
    ("K_CU", K_CU, "W/mK", "NIST Monograph 177 / NIST cryo DB: OFHC Cu (RRR~50-100) at 87 K ~390-470; 400 conservative", "VERIFIED-LITERATURE"),
    ("K_LAM_NORMAL", K_LAM_NORMAL, "W/mK", "NIST CR TRC G-10 CR curve fit, through-thickness near 87 K", "VERIFIED-LITERATURE"),
    ("K_LAM_WARP", K_LAM_WARP, "W/mK", "NIST CR TRC G-10 CR curve fit, warp direction near 87 K", "VERIFIED-LITERATURE"),
    ("K_SI", K_SI, "W/mK", "conservative bound vs Glassbrenner & Slack, J. Phys. Chem. Ref. Data 1964 (pure Si higher, doped lower at 87 K)", "VERIFIED-LITERATURE"),
    ("K_GLASS/K_SILICONE/K_SOLDER_MASK", "0.4/0.15/0.15", "W/mK", "literature order-of-magnitude; context only, not used in board resistance", "LITERATURE-ORDER"),
    ("LAr props at NBP", "see results/summary.md", "SI", "CoolProp Tegeler-Span-Wagner EOS; cross-checked vs published 85 K saturation row and BNL lar.bnl.gov (cp=1055, mu=270.7e-6)", "VERIFIED-EOS"),
    ("CSF_DEFAULT / CSF_RANGE", "0.01 (0.006-0.015)", "-", "Rohsenow, Trans. ASME 74, 969 (1952); argon value assumed inside literature range", "ASSUMPTION"),
    ("CAVITY_RADIUS_UM", CAVITY_RADIUS_UM, "um", "surface-finish assumption (rough/smooth/polished)", "ASSUMPTION"),
    ("ZUBER_CONST / ZUBER_CONSERVATIVE", "0.131 / 0.09", "-", "Zuber, Int. J. Heat Mass Transfer 2, 203 (1959); conservative variant per Kutateladze", "VERIFIED-LITERATURE"),
    ("FRITZ_COEFF / CONTACT_ANGLE_DEG", "0.0208 / 5-40", "-", "Fritz, Chem. Eng. Sci. 1935; contact-angle range assumed", "VERIFIED-LITERATURE+ASSUMPTION"),
    ("HYDRO_COLUMN_M", HYDRO_COLUMN_M, "m", "problem statement: 2 m LAr column, recondenser above vessel", "ASSUMPTION-GIVEN"),
    ("HEATSINK_FACTORS", HEATSINK_FACTORS, "x board area", "design recommendation sweep; fin spacing >= 2 mm", "ASSUMPTION"),
    ("ENHANCED_BACK_ONB_K / ENHANCED_BACK_CSF", "0.10 K / 0.005", "-", "porous/textured back-surface treatment, literature-based", "ASSUMPTION"),
    ("SIPM_SELF_HEATING_MW", SIPM_SELF_HEATING_MW, "mW/pkg", "zero at 87 K: the ~25 mW/package dark-current power is a room-temperature figure; at LAr temperature and low photon rate self-heating is taken as zero", "ASSUMPTION"),
    ("SIPM_DARK_POWER_ROOM_TEMP_MW (max)", "25 (75)", "mW/pkg", "S14161 dark current x bias at room temperature; reference only, NOT used at 87 K", "VERIFIED-DATASHEET"),
    ("PHOTOCURRENT_W_PER_10UA_CH", PHOTOCURRENT_W_PER_10UA_CH, "W", "computed: 1024 ch x 10 uA x ~40 V bias ~ 0.41 W; negligible at the low photon rates assumed in LAr", "COMPUTED"),
]
