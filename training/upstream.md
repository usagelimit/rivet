# Optional standalone high-fidelity engine research

[RocketSim](https://github.com/ZealanL/RocketSim#accuracy) is an independent approximate simulator. [RLGym](https://rlgym.org/Getting%20Started/introduction/) uses it as a headless training engine. Rivet's tested default does not depend on either. An offline sandbox simulator never needs the Rocket League game process, a PID lookup, hooks, keyboard injection, online account access, matchmaking, or anti-cheat tooling.

## Verified version, untested deployment

- [PyPI: rocketsim 2.2.1](https://pypi.org/project/rocketsim/2.2.1/) advertises Python ≥3.9 and a Windows x64 wheel. Target a clean CPython 3.11 x64 environment when testing optional integration. Package name is lowercase; Python uses case-sensitive import 'RocketSim'. The [pinned bindings source](https://github.com/mtheall/RocketSim/tree/2da51b1dac7b8127127613a5ff30e490bdd70dd8) and [build pipeline](https://github.com/mtheall/RocketSim/blob/2da51b1dac7b8127127613a5ff30e490bdd70dd8/.github/workflows/main.yml#L84-L109) show wheel installation and separate geometry provisioning. Windows runtime execution wasn't tested. The current builder's configured package index did not provide the requested wheel.
- The pinned [standalone Arena initialization](https://github.com/mtheall/RocketSim/blob/2da51b1dac7b8127127613a5ff30e490bdd70dd8/src/Sim/Arena/Arena.cpp#L450-L475) supports a no-arena Void mode. That permits isolated gravity/orientation tests, not floor support, kickoff parity or realistic goal geometry. For higher fidelity, use original authored training arena assets if their loading path is documented and validated. Don't retrieve, ship or rely on proprietary game meshes for Rivet.
- [RocketSim native source license](https://github.com/mtheall/RocketSim/blob/2da51b1dac7b8127127613a5ff30e490bdd70dd8/LICENSE) and [vendored Bullet notice](https://github.com/mtheall/RocketSim/blob/2da51b1dac7b8127127613a5ff30e490bdd70dd8/libsrc/bullet3-3.24/LICENSE.txt) differ. Keep the dependencies separate; verify notices again before distributing any executable.
- [RLViser](https://github.com/VirxEC/rlviser) is an independent standalone simulator viewer; its Python bridge and visualizer binary are not the same thing. The generated Rivet trace is ordinary JSON with our own fields, not a native .replay. The included static viewer has no third-party package or backend.

## Acceptance if integrating later

1. Pin engine, geometry hash, tick step, random inputs, and any input delay. The [RLGym engine source](https://github.com/RLGym/rlgym/blob/main/rlgym/rocket_league/sim/rocketsim_engine.py) documents configurable input latency and how inputs are submitted.
2. Use named channels and isolate airborne pitch versus yaw in a no-contact test. Then reproduce an identically seeded trace. Drive tests by the arena API only; do not connect to the game.
3. Validate inside, left, right and above the mouth separately. Native score checks can rely on geometry that the box does not contain. Require sustained floor travel and state conditions for recoveries and per-tick evidence for advanced contact claims.
4. Keep metrics for the old and new engine separate. Approximate simulator performance should not be presented as native Rocket League performance.
