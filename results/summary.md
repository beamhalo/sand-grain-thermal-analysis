# Recomputed results (regenerate with `python3 sipm_lar_thermal.py`)

## LAr properties at NBP (CoolProp)
- rho_l = 1395
- rho_v = 5.774
- h_fg = 1.611e+05
- sigma = 0.01253
- mu = 0.0002603
- k = 0.1285
- cp = 1117
- Pr = 2.264
- beta = 0.004443
- dT_dP = 9.344e-05

## Nominal board 150 mm / 1.6 mm / 0.30 mm vias
- R_board = 0.1041 K/W, k_eff = 0.6832 W/mK, dT(20 W) = 2.082 K

## Two-node solution per config and depth
### C1 nominal 150/1.6/0.30 (R_board = 0.1041 K/W)
| depth [m] | dT_F [K] | dT_B [K] | Q_F [W] | q_F [W/cm^2] |
|---|---|---|---|---|
| 0.0 | 0.4907 | 0.8384 | 3.34 | 0.01485 |
| 1.0 | 0.4907 | 0.8384 | 3.34 | 0.01485 |
| 2.0 | 0.4907 | 0.8384 | 3.34 | 0.01485 |

### C2 rec. 150/2.4/0.2 4x hs (R_board = 0.1975 K/W)
| depth [m] | dT_F [K] | dT_B [K] | Q_F [W] | q_F [W/cm^2] |
|---|---|---|---|---|
| 0.0 | 0.1714 | 0.2781 | 0.5405 | 0.002402 |
| 1.0 | 0.1714 | 0.2781 | 0.5405 | 0.002402 |
| 2.0 | 0.1714 | 0.2781 | 0.5405 | 0.002402 |

### C3 rec. 150/2.4/0.25 8x hs (R_board = 0.1744 K/W)
| depth [m] | dT_F [K] | dT_B [K] | Q_F [W] | q_F [W/cm^2] |
|---|---|---|---|---|
| 0.0 | 0.1453 | 0.2211 | 0.4351 | 0.001934 |
| 1.0 | 0.1453 | 0.2211 | 0.4351 | 0.001934 |
| 2.0 | 0.1453 | 0.2211 | 0.4351 | 0.001934 |

## Heatsink sweep (nominal board, both faces rough)
| f_hs | q_F [W/cm^2] | dT_F [K] | dT_B [K] | Q_F [W] |
|---|---|---|---|---|
| 1 | 0.01485 | 0.4907 | 0.8384 | 3.34 |
| 2 | 0.01038 | 0.4355 | 0.6785 | 2.335 |
| 4 | 0.007007 | 0.3821 | 0.5462 | 1.577 |
| 8 | 0.005289 | 0.3126 | 0.4365 | 1.19 |

## Verification vs summary
| quantity | summary | recomputed | status |
|---|---|---|---|
| R_board nominal 150/1.6/0.30 mm [K/W] | 0.104 | 0.10408721266524797 | OK |
| k_eff nominal [W/mK] | 0.69 | 0.6831877738892828 | OK |
| dT if all 20 W crossed [K] | 2.1 | 2.0817442533049593 | OK |
| Rohsenow q(1 K) [W/cm^2] | 0.11 | 0.1256550564404481 | OK |
| Rohsenow q(2 K) [W/cm^2] | 0.87 | 1.0052404515235849 | OK |
| Rohsenow q(3 K) [W/cm^2] | 2.9 | 3.3926865238921 | OK |
| Rohsenow q(5 K) [W/cm^2] | 13.6 | 15.706882055056013 | OK |
| ONB r_c=10um [K] | 0.24 | 0.23521410891727418 | OK |
| ONB r_c=2um [K] | 1.18 | 1.176070544586371 | OK |
| ONB r_c=1um [K] | 2.35 | 2.352141089172742 | OK |
| CHF Zuber 0.131 [W/cm^2] | 18.3 | 18.337186165428584 | OK |
| CHF conservative 0.09 [W/cm^2] | 12.6 | 12.598066831210476 | OK |
| dT/dP Clapeyron [1e-5 K/Pa] | 9.34 | 9.344391223602987 | OK |
| subcooling at 2 m [K] | 2.56 | 2.5573918344729907 | OK |
| T_sat local at 2 m [K] | 89.86 | 89.86039183447299 | OK |
| P_local at 2 m [bar abs] | 1.287 | 1.2869320166532923 | OK |
| vapor mass rate 20 W [1e-4 kg/s] | 1.24 | 1.2411750451639125 | OK |
| vapor volume rate 20 W [L/s] | 0.021 | 0.02149575267527177 | OK |
| Fritz D_d 5-40 deg [mm] | (0.1, 0.8) | (0.09973931618306595, 0.7979145294645276) | OK |
| h natural conv. 1 K, L=0.15 m [W/m^2K] | 16 | 244.12378334319888 | DEVIATION |
| two-node dT_B nominal [K] | 0.88 | 0.8383688501526412 | OK |
| two-node Q_F nominal [W] | 3.45 | 3.3402726899399644 | OK |
| two-node q_F nominal [W/cm^2] | 0.015 | 0.014845656399733176 | OK |
| two-node dT_F nominal [K] | 0.52 | 0.4906891763149403 | OK |
| two-node dT_F w/ BNL cp=1055 [K] | 0.52 | 0.5175194566878537 | OK |
| two-node Q_F w/ BNL cp=1055 [W] | 3.45 | 3.4315315458090705 | OK |
| ASIC 12 W on 12 mm die dT [K] | 3.3 | 4.047742978757807 | NOTE |
| SiPM 25 mW dT via board [mK] | 10 | 87.88534342888046 | DEVIATION |
