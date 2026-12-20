# Evaluation: ground shots, mechanics, then match-style practice

## Shipped scorecard

The default CLI runs rule-based **Rivet**, **chase**, and **chase-boost** against a frozen idle target in three practice scenarios. Run a separate matched block against a fixed **chase-boost** opponent. The boost-enabled comparator isolates simple access to boost more fairly than a no-boost chase. Each seed runs blue-first and on the rotated, color-swapped field. Pair blocks are independent units, not two independent wins. Report absolute goals, concessions, own-goals marked by last modeled impulse, first contact, first meaningful impulse, timeline, and when a mismatch occurs across the paired sides. Goal margin/clearances in the original box are not certified game settings.

No controls are accepted beyond bounded analogs and explicit booleans. Mutating the game state to manufacture a touch is outside the controller contract. Preflight the result when no controller acts. Report matched start, held input cadence, side swaps and number of tested seeds. RLGym reports action-window cumulative touches, not exact tick identities; record each physics tick or engine-native contact events when interpreting an advanced mechanic. The viewer uses regular 30Hz samples plus exact ticks with events. It is a visualization, not a lossless log of every input.

## Gates before describing a real trained policy

| Claim | Minimum evidence |
| --- | --- |
| Attempted move | Documented legal input sequence, significant enough to finish an intended maneuver if the physics supports it. |
| Verified move on one fixture | Actual event evidence matching the mechanic's definition; uncertainty on ambiguous contacts means unverified. Save a full relevant timeline, not just a still. |
| Reliable move | Replayable held-out starts with declared denominators and confidence interval, varied side/height/speed/boost, and a negative setup where the agent should choose a basic alternative. |
| Skill improvement | Paired seeds versus a frozen current policy, equal time, goal, arena and control resources. Report failure cases, not only a lucky clip. No competitive rank or matchmaking claims. |

[RLGym's car implementation](https://github.com/RLGym/rlgym/blob/main/rlgym/rocket_league/api/car.py) uses wheel-contact flags and a separate jump/flip availability state. A recovery test should also check floor-safe height, orientation and supported continuation. For a save, the no-op must concede on the same initial state, the candidate must touch in time, and there must be no concession over the declared continuation window.

Use separate development and withheld seed banks. Keep trace scores and clips linked to checkpoint + run identity; do not cherry-pick the only clean replay as a summary. [Agarwal et al.](https://arxiv.org/abs/2108.13264) recommend appropriate uncertainty for RL benchmarks. A future confidence interval should resample by seed block and keep color swaps together. The current modest fixture counts are diagnostic, not estimates for native matches.
