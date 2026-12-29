# Lock log — episode 06

## lock-1 — 2026-12-28 01:56 UTC, before any model saw the task

Draw: Bitcoin block **982066**. Latest block at the time of the lock: 981922.

| File | SHA-256 |
|---|---|
| `engine/duel.py` | `d8c49f67defe9f591a57cefd4276ce93a209f7d11ea2f70a451b43a89ed04462` |
| `engine/validate.py` | `1868822463af99bcbf57327445e05324f9502e883cfc99907e8a6b025a08abf3` |
| `engine/bracket.py` | `51b3ceb2d880e6c75334d6b17ba3a6a7124cf15d698eb593973537d84e0014d1` |
| `engine/simulate.py` | `393c613f5ed51c54096773236f8d89ecb6ad04f28e7c725bc1e3bf4b64cc634a` |
| `engine/run_round.py` | `a6880f2e22fbd2402f3d3d251b185b3e55953970b705e0508dda66e62b549fb5` |
| `engine/grid.py` | `dcbe73262dd68ec53097fdd3edbc7dd0756b27193cd5bd54e55cce3289fc30ba` |
| `engine/prompt_tower.md` | `e8486364fb5737f3bf123ed7ea0614a91d55f1f32ec792b4b4242b2d6ba6477d` |
| `engine/prompt_strike.md` | `2f245dc407a5c9b0f27eef150467d5e2c9c2ed5666917929e86fe7bfedacaae0` |
| `engine/part_strike.md` | `b1c1579fce96628a3f872e58939b7dd126d6a8f8ebe4a9a3ae0264fef3b76a3d` |
| `engine/part_duel.md` | `a01187193296b2aa85bd3a796df21cd9e5884ff3141e12d50705ef2142e73472` |
| `engine/models.json` | `9873c8b7aa4152e1c058b9cf481011f3303510a0548d0b4f286178981f4dbfa8` |
| `engine/RULES.md` | `6a1973de73b395a011dca5bdd99b0fff4f3078533a6481a559f9a45ea7b592c1` |
| `engine/reference/textbook.json` | `4ac62b8b67a110f6ccb9d37db52803572bb178915640c144145dda9e8c611778` |

Line-up: the same seven models and versions as in episode 05. The reference tower `TEXTBOOK TOWER` is the same as in episode 05.

## lock-2 — 2026-12-28 15:09 UTC, before any model saw the task

**lock-1 is void.** It was replaced before a single request was sent to a model. Draw: Bitcoin block **982162** instead of 982066. Latest block at the time of the lock: 982018.

### Why

With the 5 kg ball and strikes allowed from 0.80 m, strong towers stood through all 60 levels from many directions. Too many duels would have ended 60 : 60 and been decided by the amount of wood instead of the strike.

### What changed

- Ball: 10 kg instead of 5 kg. The speeds stay the same.
- Strike height: 1.20–1.60 m instead of 0.80–1.60 m.
- Default strike: the middle of the face at 1.40 m, the centre of the new zone.
- New: a rematch if both towers survive all 60 levels. Each model picks one new strike at the same tower. The worst-case cost of a round now includes it.
- Weak-spot grid: heights 1.2, 1.3, 1.4, 1.5 and 1.6 m.

### What we checked

Four of our own test towers and two strong towers from an episode that is not out yet. Numbers are the levels a tower holds, median of three runs. No model was asked anything.

| Tower | Lowest of 6 points tested | Where | Default strike |
|---|---|---|---|
| strong tower A | 14 | edge, 1.6 m | 15 |
| strong tower B | 13 | edge, 1.6 m | 10 |
| `medium` | 5 | edge, 1.2 m | 6 |
| `strong` | 5 | middle of the face and edge, 1.2 m | 8 |
| `TEXTBOOK TOWER` | 8 | edge, 1.2 m | 9 |
| `trick_fence` | 4 | edge, 1.6 m | 7 |

- Grid points where a strong tower holds more than 45 levels (one run each): 7 of 120 (5.8 %) for tower A, 1 of 120 (0.8 %) for tower B. All of them graze a corner; none hits the middle of a face. Our limit was 15 %. The first version of this condition, no such points at all, was not met and was relaxed by the human organiser.
- Three runs of the same strike differed by at most 3 levels at 30 of 36 points. The larger differences were all on the two strong towers.
- Sometimes a tower falls at one level and stands at a higher one: 13 of 284 levels tested above a fall. The score still counts levels up to the first fall.

| File | SHA-256 |
|---|---|
| `engine/duel.py` | `183e20a50f6c9cae3b65cbd84a7cafe4ee30d2684184d3a8e1ff8ec40f490e69` |
| `engine/validate.py` | `7562f15aaf07bad3fba30c9ca426e42aaab3dddebf2a4deb1c648beffe70ea0a` |
| `engine/bracket.py` | `50c234ca7175bff62300237d1af11e829765c72cebf627118897d248cef132ec` |
| `engine/simulate.py` | `34200ed1e06fed54c38aa8d0757102f17fcdca2bc9f13593709de84d524edb81` |
| `engine/run_round.py` | `4e695b08eff944b266766ac6c7bd2fa2d43fc049a7e392d02e30ecf16af271c8` |
| `engine/grid.py` | `db3c338b15b5840b73bcb76d76ce25ddf42a29d02ee02f715bb614af0361ba67` |
| `engine/prompt_tower.md` | `e8486364fb5737f3bf123ed7ea0614a91d55f1f32ec792b4b4242b2d6ba6477d` |
| `engine/prompt_strike.md` | `3ae2de8275fe526287ac95bcea4f92fda14af79fd05c6aef5ef39f9ec9ff3cd6` |
| `engine/part_strike.md` | `de5101b2ff4dee481ff0b6982f550bed7704a925be753705d6544535e9d82951` |
| `engine/part_duel.md` | `7700871e5b6fa1d2b55b7213c5a4a34a091c2c7752235fc6b888d5a6544722fb` |
| `engine/part_rematch.md` | `180668fb2b020949c23020347b9e0accaca74e022477602ed54b228f3248bf10` |
| `engine/models.json` | `9873c8b7aa4152e1c058b9cf481011f3303510a0548d0b4f286178981f4dbfa8` |
| `engine/RULES.md` | `8fb174df03f77ef74a013367e0189c066073feefcc71d9fab12b241f77617b1a` |
| `engine/reference/textbook.json` | `4ac62b8b67a110f6ccb9d37db52803572bb178915640c144145dda9e8c611778` |

Line-up and reference tower: unchanged.

## Draw — 2026-12-29 12:50 UTC

Bitcoin block **982162**, block time 2026-12-29 11:43 UTC, 6 confirmations when the draw was made. Hash, the same in two block explorers:

`00000000000000000000c4fed46420596a53c2f099972cf0d32ce9fe043745fc`

| Quarter-final | | |
|---|---|---|
| 1 | Gemini 4 Carbon | Grok 4.7 |
| 2 | DeepSeek V4.1 | Claude Fable 5.2 |
| 3 | TEXTBOOK TOWER | GPT-6.3 Astra |
| 4 | Kimi K3.1 Pro | Qwen4 Max |

The winners of duels 1 and 2 meet in one semi-final, the winners of duels 3 and 4 in the other. Saved in `draw.json`. Check: `python engine/bracket.py 00000000000000000000c4fed46420596a53c2f099972cf0d32ce9fe043745fc`. No strike had been requested from any model when this was written.
