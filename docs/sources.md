# Source audit — every numeric input

Machine-readable twin: `results/sources.csv` (generated from `constants.py`).
Status codes: VERIFIED-CONSTANT / VERIFIED-EOS / VERIFIED-DATASHEET / VERIFIED-LITERATURE /
LITERATURE-ORDER / ASSUMPTION / ASSUMPTION-GIVEN / COMPUTED.

Well-established constants of nature (g = 9.80665 m/s², 1 atm = 101325 Pa) are exempt
from the sourcing requirement and are not listed.

| constant | value | unit | source | status |
|---|---|---|---|---|
| T_NBP | 87.303 | K | [NIST Chemistry WebBook](https://webbook.nist.gov/cgi/cbook.cgi?ID=C7440371); CoolProp EOS gives Psat(87.303 K) = 1.01334 bar | VERIFIED-EOS |
| board side sweep / nominal | 120 / 150 / 200 | mm | problem statement (repo README) | ASSUMPTION-GIVEN |
| board thickness sweep | 1.0 / 1.6 / 2.4 | mm | design, 4-layer | ASSUMPTION |
| SiPM packages | 16 | pcs | problem statement | ASSUMPTION-GIVEN |
| channels per package | 64 (8×8, 3.0×3.0 mm cells) | ch | [Hamamatsu S14160/S14161 datasheet KAPD1064E](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/s14160_s14161_series_kapd1064e.pdf) | VERIFIED-DATASHEET |
| total channels | 1024 | ch | 16 × 64 | COMPUTED |
| SiPM package | 25.8 × 25.8 × 1.35 | mm | Hamamatsu KAPD1064E dimensional drawing | VERIFIED-DATASHEET |
| silicone coat | 0.15 | mm | design assumption | ASSUMPTION |
| window refractive index | 1.57 | – | Hamamatsu datasheet / borosilicate glass; optical note only, **not used** in the thermal computation | VERIFIED-DATASHEET |
| back-side power P | 20 | W | problem statement (repo README) | ASSUMPTION-GIVEN |
| ASIC die | 12 × 12 | mm | hotspot-check assumption | ASSUMPTION |
| vias N | 1024 | – | problem statement: one via per channel | ASSUMPTION-GIVEN |
| via drill sweep | 0.15–0.40 | mm | PCB manufacturing range | ASSUMPTION |
| via plating | 25 | µm | standard PCB plating (IPC) | ASSUMPTION |
| k_Cu at 87 K | 400 | W/m·K | [NIST Monograph 177](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nistmonograph177.pdf) / [NIST cryo DB](https://trc.nist.gov/cryogenics/): OFHC Cu RRR 50–100 → 390–470 at 87 K; 400 is the conservative pick | VERIFIED-LITERATURE |
| k G-10 normal / warp | 0.29 / 0.41 | W/m·K | [NIST CR TRC, G-10 CR fit](https://trc.nist.gov/cryogenics/materials/G-10%20CR%20Fiberglass%20Epoxy/G10CRFiberglassEpoxy_rev.htm) near 87 K | VERIFIED-LITERATURE |
| k Si die | 300 | W/m·K | conservative bound vs Glassbrenner & Slack, J. Phys. Chem. Ref. Data 33, 83 (1964) (pure Si higher, doped lower at 87 K) | VERIFIED-LITERATURE |
| k glass / silicone / solder mask | 0.4 / 0.15 / 0.15 | W/m·K | literature order-of-magnitude; context only, not used in board R | LITERATURE-ORDER |
| LAr properties at NBP (ρ_l 1395.4, ρ_v 5.774 kg/m³, h_fg 161.1 kJ/kg, σ 12.53 mN/m, μ 260 µPa·s, k 0.1285 W/m·K, cp 1117 J/kg·K, Pr 2.264, β 4.44e-3, dT/dP 9.344e-5 K/Pa) | see `results/summary.md` | SI | CoolProp [Tegeler–Span–Wagner EOS](https://coolprop.org/); cross-checked against the published 85 K saturation row (ρ_l 1409.5, ρ_v 4.591, h_fg 162.8) and [BNL LAr tables](https://lar.bnl.gov/properties/) (cp 1055, μ 270.7 µPa·s) | VERIFIED-EOS |
| Rohsenow exponent | 3 | – | Rohsenow, Trans. ASME 74, 969 (1952) | VERIFIED-LITERATURE |
| C_sf | 0.01 (range 0.006–0.015) | – | Rohsenow (1952); fluid–surface coefficient; argon value assumed inside the literature range | ASSUMPTION |
| ONB cavity radii | 10 / 2 / 1 | µm | surface-finish assumption (rough / smooth / polished) | ASSUMPTION |
| Zuber CHF constant | 0.131 (conservative 0.09) | – | Zuber, Int. J. Heat Mass Transfer 2, 203 (1959); conservative variant per Kutateladze | VERIFIED-LITERATURE |
| Churchill–Chu coefficients | 0.825 / 0.387 / 0.492 etc. | – | Churchill & Chu, Int. J. Heat Mass Transfer 18, 1387 (1975) | VERIFIED-LITERATURE |
| Fritz coefficient / contact angle | 0.0208 / 5–40 | – / deg | Fritz, Chem. Eng. Sci. (1935); angle range assumed | VERIFIED-LITERATURE+ASSUMPTION |
| hydrostatic column | 2 | m | problem statement: 2 m LAr column, recondenser above vessel | ASSUMPTION-GIVEN |
| heatsink factors | 1 / 2 / 4 / 8 | × board area | design recommendation sweep; fin spacing ≥ 2 mm | ASSUMPTION |
| enhanced back ONB / C_sf | 0.10 K / 0.005 | – | porous/textured surface treatment, literature-based | ASSUMPTION |
| SiPM self-heating at 87 K | 0 | mW/pkg | zero by assumption: the ~25 mW/pkg dark-current power is a room-temperature figure; at LAr temperature and low photon rate self-heating is negligible | ASSUMPTION |
| SiPM dark power at room temp (reference only, not used at 87 K) | 25 (max 75) | mW/pkg | S14161 dark current × bias voltage at 20 °C | VERIFIED-DATASHEET |
| photocurrent power | 0.4 per 10 µA/ch | W | computed: 1024 ch × 10 µA × ~40 V ≈ 0.41 W; negligible at assumed LAr photon rates | COMPUTED |

All derived numbers (R_board, boiling curve, ONB, CHF, two-node solution, sweeps) are
computed by `sipm_lar_thermal.py` from the above and checked against the original summary
in `results/verification.csv`.
