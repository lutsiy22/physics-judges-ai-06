# Physics Judges AI — Episode 06: the duel

Seven AI models each design one tower out of pine sticks. Then they meet in a knockout tournament: before every duel, each model gets the blueprint of its opponent's tower and chooses where a wrecking ball will hit it. The tower that withstands less is out. A Blender rigid-body simulation decides everything.

**The rules, prompts, simulation code, reference tower and test grid were locked here before any model saw the task** (tag `lock-2`; the first lock was replaced before any request was sent, see [`LOCK_LOG.md`](LOCK_LOG.md)). Every request, every raw answer and all results will be added after the contest.

## Rules in short

Full rules: [`engine/RULES.md`](engine/RULES.md). What the models read: [`engine/prompt_tower.md`](engine/prompt_tower.md) and [`engine/prompt_strike.md`](engine/prompt_strike.md), both with [`engine/part_strike.md`](engine/part_strike.md) and [`engine/part_duel.md`](engine/part_duel.md) inserted.

- Eight towers: seven by AI models and our own `TEXTBOOK TOWER`. Quarter-finals, semi-finals, final.
- **The draw comes from the hash of Bitcoin block 982162**, which did not exist yet when the rules were locked.
- One tower for the whole tournament: pine sticks 3 × 3 cm, 5–80 cm long, 60 m in total, at most 200 sticks and 150 nodes. Footprint 0.6 × 0.6 m, roof at 2.00–2.10 m with an 8 kg plate on top.
- A strike is a height (1.20–1.60 m), a direction and a sideways offset. Ball: 10 kg, 0.70 m.
- Level N hits at 0.12·N m/s, up to Level 60, with a fresh copy of the tower for every level. A tower fails when the centre of its roof drops below 75 % of the starting height.
- Three runs with small, fixed aiming errors; the score is their median.
- If both towers survive all 60 levels, each model picks one new strike at the same tower: [`engine/part_rematch.md`](engine/part_rematch.md). Any other tie → half a level more → less wood.
- Nobody is told who built the opponent's tower or what happened in earlier duels.
- With each strike, the model predicts the level at which the tower will fall. The prediction does not affect the result.
- 64,000 output tokens for the tower, 32,000 for a strike, reasoning included, for every model. One correction each.

## Honesty notes

- **Conflict of interest.** The test rig, the scoring scripts and the prompts were built with help from Claude, which is also a contestant. That is why everything is locked and published before the contest, and every judgement call is made by a human.
- **Joints, not sticks.** In this simulation the sticks never bend or snap; all the weakness is in the glued joints. The cable of the ball does not collide with anything.
- **Test data is made up.** `mock.py`, `test_path.py`, `trial.py` and `trial_rematch.py` run the tournament with invented answers and our own test towers under the models' names. Who fails or wins there says nothing about the models.
- Model names are shown as text only. No company sponsored or reviewed this video.

## Checking it yourself

```
python verify_fingerprints.py                    # fingerprints at the tags lock-1, lock-2 and at HEAD
cd engine
python bracket.py <hash of block 982162>         # the draw
python -X utf8 test_path.py                      # the whole tournament on ready-made towers, no network, no Blender
python -X utf8 run_round.py --dry-run            # prices and worst-case cost, no requests to the models
python -X utf8 trial.py <empty folder>           # the same tournament with real physics, takes over an hour
python -X utf8 trial_rematch.py <empty folder>   # the rematch with real physics on a short scale
```

Simulations need Blender 5.3 (`BLENDER` environment variable, or the default path in `simulate.py`). Console messages and code comments are partly in Russian.
