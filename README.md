# Rivet · Offline Practice Lab

A standalone car-soccer opponent and training sandbox. Rivet drives in its own simplified arena using bounded car controls. It does not connect to Rocket League, control your account, or play online matches.

**What is built:** a rule-based opponent, fixed-step practice physics, a local playable window, a trace viewer, paired benchmarks, and a research notebook. The box is a teaching model, not Rocket League or a branch of RocketSim. The starter policy is not a trained neural network.

## Start on Windows

Install a standard desktop Python 3.10 or newer (Windows Python 3.11 x64 recommended). From the repository folder:

- Double-click **start-practice.bat**, or run `py -3 -m rivet.practice`. You are blue; Rivet is orange. The window owns its keys, and clears them on focus loss. WASD/arrows steer, Space jumps, Shift boosts, Ctrl is handbrake, Q/E roll in the air, and R restarts the local round. You can check Tk with `py -3 -m tkinter`.
- For a no-GUI run, use `py -3 -m rivet --seed 4 --trace shot.json`. Open **viewer/index.html** in a browser, then choose **Open local trace**. It works without a server.
- To inspect the press/release dodge drill, use `py -3 -m rivet --scenario dodge-demo --blue dodge-demo --seconds 2 --trace dodge.json`. It shows a modeled directional dodge and landing, not a validated real-game speedflip.

Use `python3` instead of `py -3` on Linux/macOS. The CLI uses only the standard library. The desktop window needs a Python build with GUI-capable Tk; Windows/Tk rendering was not tested on this build host.

## Verify

```console
python -m unittest discover -s tests -v
python -m rivet.evaluate --start 27100 --seeds 24 --seconds 10 --json idle.json
python -m rivet.evaluate --start 27100 --seeds 24 --seconds 10 --opponent chase-boost --json active.json
python -m rivet.tune --seeds 9 --json development.json
```

The training grid produces experimental settings and does not replace the shipped policy. The benchmark gives drill outcomes, not a competitive rating. See [the full training notebook](training/README.md) and [measured results](training/session-log.md).

## Boundaries

No network, process injection, client hooks, match queues, account sign-in, stealth features, game files, downloaded bot weights, or OS-level input emulation. The box does not model car-car impacts, native rounded corner/goal geometry, native wheels/suspension, powerups or standard boosts/pad routes. It's an original local prototype informed by published mechanics research, not affiliated with Psyonix or Epic Games.
