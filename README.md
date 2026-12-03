# sand-grain-thermal-analysis

A thermal assessment of a PCB operated fully submerged in liquid argon (LAr), and of the
measures needed to keep its SiPM face free of bubbles.

## The problem

The board carries a matrix of 1024 Hamamatsu SiPMs (S14161 series, used as the material
reference) on one face. The opposite face holds the readout ASIC and its linear regulators,
which together dissipate about 20 W. At least one via per channel crosses the board, so the
two faces are thermally coupled through the laminate and the via field.

Bubbles on the SiPM face are an optical failure mode, not a thermal one: any vapour attached
to or passing over the windows degrades light collection. The question is therefore not only
whether the board survives, but whether the front surface stays below the threshold where
nucleate boiling begins.

The available pressure is limited to the hydrostatic head of a 2 m liquid-argon column, with
the recondenser above the vessel. There is no additional gas overpressure to suppress
boiling, so subcooling cannot be bought with pressure.

## Approach

The analysis treats boiling inception as the governing constraint. Every wetted surface has
an onset-of-nucleate-boiling (ONB) superheat, set mainly by the size and density of surface
cavities: large cavities nucleate at small superheat, a smooth and well-wetted surface
requires much more. The 20 W from the ASIC side must cross the board to reach the liquid, so
the front-face superheat is driven by two things: how hot the back face runs, and the
through-board resistance between them.

That coupling suggests a deliberate asymmetry. If the back face is engineered to nucleate
early, it pins itself close to the liquid temperature and starves the heat flow crossing to
the front. The front, meanwhile, can be passivated so that even the reduced flux it receives
stays below its own ONB.

## Findings

Differential surface treatment works, and it is the single most effective lever available.

- **Baseline, both faces plain.** The back face runs about 0.9 K above the liquid, roughly
  2.3 W crosses the board, and the front sits near 0.45 K superheat. That is above a
  typical rough-surface ONB of about 0.24 K, so the front boils.
- **Enhanced back face.** A porous or laser-textured back surface nucleates at roughly
  0.1 K. The back then boils at 0.23-0.29 K superheat and the heat crossing the board falls
  to well under a watt. With a heatsink of 4-8x the board area, the front superheat drops to
  about 0.22-0.24 K, at or below the rough-surface threshold.
- **Passivated front face.** Filled and capped vias, full solder mask, and a polished finish
  raise the front ONB to roughly 1.2 K. In the 20 W, 150 mm case the front then stays below
  threshold in every configuration tested, including a plain back face with no heatsink at
  all.
- **Both together.** Neither treatment needs the other to succeed in the nominal case, which
  is exactly why applying both is worthwhile: the margin absorbs scratches, handling damage,
  higher power, or a smaller board.

The dominant practical result is that a heatsink enlarged to several times the board area
buys relatively little on its own unless the back face is also made to nucleate early. Area
alone mostly lowers the back superheat; surface treatment is what keeps the front safe.

## Recommendations

- **Back face and heatsink.** Sintered porous copper, laser-textured microcavities, or
  controlled roughness with 10-100 um cavities, targeting an ONB of roughly 0.1-0.3 K. These
  surfaces also tend to raise the critical heat flux, which adds margin on the ASIC side.
  Keep fin spacing at or above 2 mm so the 0.1-0.4 mm bubbles do not blanket the fins.
- **Front face.** Via-in-pad filled and plated over, solder mask across all exposed laminate
  and copper, no scratches, and nothing covering the SiPM windows themselves.
- **Heatsink sizing.** At least 4-8x the board area on the ASIC side to reach the bubble-free
  regime with a rough front surface.

## Caveats

- Use inorganic, copper-based treatments on the back only. Avoid organic coatings anywhere in
  the LAr, both for purity reasons and because gas trapped in porous layers shifts ONB on the
  first cool-down.
- Degas the assembly thoroughly. ONB exhibits hysteresis: once the enhanced sites are wetted
  and active they stay active at low superheat, which is the desired behaviour on the back.
- Verify CTE compatibility of any porous layer against the copper heatsink across 300 K to
  87 K cycling.
- The front passivation is the fragile element. A single scratch or unfilled via is a cavity
  of 10 um or more, with an ONB flux low enough to nucleate. This is the strongest argument
  for combining both treatments rather than relying on one.
- All fluxes scale as q proportional to P/A. Numbers must be rescaled for a different board
  size or dissipated power.

## Reference model

A 150 mm board, 2.4 mm thick, with 0.20 mm vias and 20 W dissipated, evaluated at the liquid
surface. Boiling is described with the Rohsenow correlation using the surface constant as the
per-face parameter, with separate ONB thresholds and surface constants for the enhanced back,
the rough front, and the passivated front. Liquid-argon properties are taken from published
NIST and CoolProp data, with a surface tension of about 12.5 mN/m.
