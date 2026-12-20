# Rivet training notebook

The purpose is a **standalone practice opponent**, not an online match bot. Run it on owned, synthetic scenarios. No Rocket League installation, game accounts, network access, client adapter, replay extraction, or input device access is needed for the current prototype.

| Question | Notebook |
| --- | --- |
| Which real mechanics informed the model, and what does it simplify? | [Physics and controls](physics.md) |
| What counts as having executed a trick? | [Mechanic ladder and fixtures](mechanics.md) |
| How should a learned policy be trained without rewarding nonsense? | [Curriculum and self-play](learning.md) |
| How do I tell a pretty demonstration from reliable play? | [Evaluation protocol](evaluation.md) |
| Which optional simulator is suitable on Windows later? | [Standalone simulator integration](upstream.md) |
| What was changed after critique and what actually ran? | [Session log](session-log.md) |

Each note distinguishes upstream source facts, original test proposals, and measured Rivet results. The bundled engine is a box-arena teaching model. It is not Rocket League or RocketSim. The included policy is rule-based; there are no trained neural-network weights yet.
