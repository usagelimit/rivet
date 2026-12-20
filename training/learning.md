# RLGym curriculum and opponent selection

[Training an Agent](https://rlgym.org/Rocket%20League/training_an_agent/) demonstrates a 1v1 RocketSim-backed example with an eight-tick action repeat and separate goal/timeout rules. Eight ticks at 120 Hz is 15 policy decisions a second; neither the car nor the ball runs at 15 Hz. Log simulation ticks, policy decisions, and learner transitions separately. Do not promise RL training throughput from a physics-only benchmark, or call a coded heuristic a trained checkpoint.

Start with normalized camera-independent state: positions relative to the car, car orientation basis, velocities, boost, possession and eligible controls. Invert orange canonically; order and normalize features identically in both training and evaluation. Pin an explicit observation layout and action ordering, and freeze both for a checkpoint. [RLGym's reference observations](https://github.com/RLGym/rlgym/blob/main/rlgym/rocket_league/obs_builders/default_obs.py) illustrate team-inverted pads as well as ball/car state. [Reference action table](https://github.com/RLGym/rlgym/blob/main/rlgym/rocket_league/action_parsers/lookup_table_action.py) is a catalog of discrete legal controls, not permission to teleport, update velocity directly, or force contacts. Do not connect either model to the game client.

## Progression

1. **Ground:** safe approach, direct productive hit, finish from repeatable starts. Score goal outcome separately from touch.
2. **Recovery:** out-of-position and rolling balls, saves with an idle baseline that genuinely concedes, stable landing, and resource budgeting.
3. **Air:** first contact, angle and post-hit recovery; add high ball paths, missed/low-boost cases, and opponent pressure.
4. **Creative decisions:** backboard double tap or other work validated by real sim contact events. Test the option to abstain in setups where a standard shot is better.
5. **Self-play:** introduce frozen scripted opponents and a small mixture of older checkpoints before simply training on the newest policy. [Bansal et al.](https://arxiv.org/html/1710.03748) motivate mixtures of historical policies; mirror self-play winning 50% does not show a policy improved.

[Zealan's PPO notes](https://github.com/ZealanL/RLGym-PPO-Guide/blob/main/making_a_good_bot.md) describe repeated weak taps and high-wall touches as possible reward exploits. Keep a sparse outcome base. If shaping is necessary, cap repeatable shaping within an episode and require useful exit direction or new possession; evaluate without treating shaped reward as wins. Keep ordinary kickoff starts in evaluation so an easier curriculum does not hide basic regression. [Necto's authored sampler](https://github.com/Rolv-Arild/Necto/blob/master/training/state.py) is an example of mixed scenario resets, not a turnkey recipe or source of compatible weights. It has a [noncommercial share-alike license](https://github.com/Rolv-Arild/Necto/blob/master/LICENSE); Rivet does not import it.

## Correctness before GPU time

- [One RLGym v2 PPO wrapper](https://github.com/AechPro/rlgym-ppo/blob/main/rlgym_ppo/util/rlgym_v2_gym_wrapper.py) has a no-op seed method and a reusable observation buffer. Own the scenario RNG, log explicit initial conditions, verify the reset trace, and copy arrays retained for later.
- [Gymnasium's termination/truncation note](https://farama.org/Gymnasium-Terminated-Truncated-Step-API) distinguishes a true task terminal from a purely external time cap. Preserve those flags separately and bootstrap only as appropriate.
- Time the complete rollout→learner path before budgeting runs. Report host CPU/GPU, process count, steps/second methodology, model hash, seeds, and checkpoint metrics. No PPO training, model download, or Windows hardware benchmark has been performed for the shipped prototype.

## Measurable next checkpoint budget

After a validated engine is installed, replay 1,000 fixed decisions twice on one pinned machine and once from the opposite side. Match event order and ticks; use declared tolerances for cross-platform floating-point comparison. Run 1/2/4 CPU-worker trials with the same small policy and input tape; optionally compare a CUDA learner at the best worker count. In each condition discard a 30-second warmup, then measure three 60-second windows for environment decisions, end-to-end updates, RSS and VRAM. Treat a ≥15% whole-loop gain with memory headroom as a proposed CUDA-selection gate, not a performance fact. An initial 2×128 network at up to 250,000 transitions or 10 minutes is a compatibility smoke, not a quality promise. Load initial, first-update and last checkpoint from a fresh process and compare golden observations/logits. Keep evaluation independent of training RNG and save schema + normalizer along with any weights.
