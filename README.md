# sand-grain-thermal-analysis

Context and operating conditions for a thermal analysis of a PCB operated submerged in
liquid argon (LAr).

## The board

A PCB is submerged in liquid argon. One face carries a matrix of 1024 Hamamatsu SiPMs; the
S14161 datasheet is the material reference for the SiPM. The opposite face carries the ASIC
that reads the SiPMs out, together with its linear regulators. The ASIC and the regulators
dissipate about 20 W in total.

At a minimum there is one via per channel crossing the board, so the two faces are thermally
coupled through the via field.

## The concern

The concern is the formation of bubbles on the SiPM surface. This is an optical requirement
rather than a thermal one: vapour on or over the SiPM windows degrades light collection, so
as much as possible must be done to avoid bubbles on the front (SiPM) side.

## Operating conditions

- The available pressure is limited to that which can be exerted by a 2 m liquid-argon
  column, with the recondenser above the vessel.
- No additional gas overpressure is available.

## Requirements

- The front (SiPM) face must be kept as free of bubbles as possible.
- The back face should be made to nucleate and bubble before the front, achieved by suitable
  surface treatment of the two faces.

## Task

Evaluate the thermal properties of this board, taking all components into account.

## Notes

- Repository created 2026-12-03 by beamhalo.
- Analysis session held 2026-12-03.
