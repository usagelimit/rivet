# Build and research log

## 2026-12-20 · first implementation and critique

- Six requested GPT-6.2 Astra Ultra research tracks covered physics/units, professional mechanics, training methods, evaluation, cross-platform simulator interfaces and baseline controls. References are linked in the dedicated notes. The Python package was written for an independent box arena, not a Rocket League client.
- First implementation used a throttle-dependent turning sign. Independent review reproduced yaw in place and instant reversed steering while still braking forward. Changed to signed measured travel and a documented piecewise steering calibration; now parked control does not turn the car and braking does not reverse the steering direction while the car is moving forward.
- First reviewer found four subtle false passes: blue-first tie resolution altered contested play, an orange dodge demo did nothing, a diagonal ball could enter through a modeled goal corner, and an overlapping separating ball could appear to be an offensive touch. Added simultaneous tie handling, mirrored dodge action, swept goal entry and distinct contact/impact labels. Added corresponding regressions.
- Separate angle fixture exposed shots missing despite a strong touch. A straight contact ray now screens stationary attempts whose projected goal crossing is outside the mouth. That ray is not a contact solver; moving ball shots have a different limit and remain much less reliable. Fixed alternating full-lock control when a target crosses the ±180° heading boundary.
- The box initially counted a roof-floor hit as a landed car and snapped it flat. A later test now requires upright travel for the modeled landing, and a valid second press integrates a visible box rotation. Neither establishes native flip-cancel, air dribble, or four-wheel recovery behavior.
- Normal entry-point tests exported deterministic JSON traces with exact tick labels. Viewer logic consumed actual exported files and exercised seek, play toggle, and invalid trace handling using DOM/Canvas doubles. A local Tk interface uses only its own focused window. Tk is installed in the Linux executor but the executor has no display, so there is no desktop or Windows visual smoke result.
- Published research gates separate meaningful forward contact from an actual goal, and the backboard-double-tap checker tests synthetic evidence sequences only, including mirrored success and intervening-contact/time/ownership failures. One practiced dodge has no bearing on advanced trick proficiency.

## Measured box benchmark

Policy versus fixed idle or simple boost-chase opponent. Three scenarios, seed bank 27100–27123, each seen from both color orientations, 10 seconds max, first goal ends the episode. The 48 rows per cell represent 24 paired seed blocks, not 48 independent reps. Full per-run rows: [idle](box-benchmark-idle.csv), [active](box-benchmark-active.csv). Negative results are retained.

| Opponent | Scenario | Rivet goals / conceded | Boost-chase comparator goals / conceded |
| --- | --- | ---: | ---: |
| Idle | Ground shot | 42 / 0 | 24 / 0 |
| Idle | Rolling ball | 18 / 0 | 0 / 0 |
| Idle | Wrong side | 10 / 0 | 0 / 0 |
| Boost-chase | Ground shot | 44 / 2 | 26 / 0 |
| Boost-chase | Rolling ball | 14 / 0 | 0 / 0 |
| Boost-chase | Wrong side | 0 / 12 | 0 / 0 |

The largest actionable failure is wrong-side recovery under pressure. These are small paired box drill counts, not match wins, native opponent play or rank. "Boost-chase" uses the same fixed simple chase policy with boost enabled, not an imported competitive model. [Development grid](development-grid.json) is deliberately separate: a longer ball lead won the small development bank, but it was not promoted silently into the published baseline.
