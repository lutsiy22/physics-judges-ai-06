# Duel rules — episode 06

Locked and published before any model saw the task. What the models are told is in `prompt_tower.md`, `prompt_strike.md`, `part_strike.md`, `part_duel.md` and `part_rematch.md`. This file adds the rules for us, the organisers.

## Tournament

- Eight towers: one from each of seven AI models, and `TEXTBOOK TOWER`, our own plain lattice tower (`reference/textbook.json`). Knockout: four quarter-finals, two semi-finals, one final.
- Every model designs **one** tower for the whole tournament and cannot change it. The building materials, the limits and the 8 kg roof are the same as in episode 05.
- Every model knows in advance that its opponents will see the blueprint and choose where to hit.
- `TEXTBOOK TOWER` plays like everyone else and can go through. If it wins the final, we say so: no model won.

## The draw

The pairs come from the hash of a Bitcoin block that did not exist yet when these rules were locked. Nobody can know or choose it in advance, and anyone can check it. **The block number is 982162.** When the rules were locked, the latest block was 982018; 144 blocks take about a day.

1. The rules, prompts, engine, model list, reference tower, test grid and block number are committed. The commit gets the tag `lock-2` and is pushed to the public repository **before block 982162 is mined**.
2. When the block has at least six confirmations, we take its hash in the usual form shown by every block explorer: 64 hexadecimal characters, lower case, leading zeros included. `python bracket.py <block hash>` makes the draw. For each participant (`claude`, `deepseek`, `gemini`, `gpt`, `grok`, `kimi`, `qwen`, `textbook`) it takes the SHA-256 of the text `<block hash>:<participant>` and sorts the eight results in ascending order. Places 1–2, 3–4, 5–6 and 7–8 meet in the quarter-finals. The winners of the first two duels meet in one semi-final, the winners of the last two in the other.
3. The block hash and the bracket are written to `draw.json` and to `LOCK_LOG.md` in a new commit, which is pushed before the first strike is requested.

The towers may be designed before the draw. The quarter-finals start only after it.

If the rules are published after block 982162 has been mined, or if a locked file has to change before the first request to a model, the lock is void: there is a new lock with a new tag and a new block number, and the reason goes into the log. No request is sent to a model until the lock is public. After the first request, neither the rules nor the block number change, and the draw is never repeated.

## A duel

1. Each model gets the blueprint of the opponent's tower: nodes, sticks and roof nodes, in a uniform order. It does not get the tower's name, its explanation or its weak spot, nor who built it.
2. Each model chooses one strike: height 1.20–1.60 m, direction 0–360° and sideways offset. The ball must be aimed at the tower: at the chosen height the offset may not go beyond the outermost sticks (tolerance 1.5 cm).
3. **Nobody is told** who the opponent is, or what happened in earlier duels. Every request starts a new conversation. In a rematch a model is told only its own first strike and its result.
4. All strikes of a round are collected before any of its tests start.
5. Each tower is hit by the opponent's strike (a 10 kg ball, 0.70 m in diameter) at Level 1, 2, 3 … up to 60, with an impact speed of 0.12 m/s per level and a fresh copy of the tower for every level, until the first fail. A tower fails when the centre of the roof drops below 75 % of its starting height.
6. Every strike is run three times: exactly as aimed; +1 cm in offset, +1 cm in height, +1.5° in direction; and −1 cm, −1 cm, −1.5°. The shifts are the same for every tower. They can move the ball up to 1 cm outside the allowed zone. **The score is the median of the three runs.**
7. **The tower with the lower score is out.**

### Rematch at 60 : 60

If both towers of a duel survive all 60 levels (both scores are 60), the duel is replayed **once** with new strikes against the same two towers.

1. Each model gets the same blueprint again and is told its own first strike and that the tower survived all 60 levels. It is still not told who the opponent is.
2. The new strike must differ from the first by at least 5 cm in height, or at least 5 cm in offset, or at least 10° in direction. The same point on another side of a symmetrical tower counts as a new strike.
3. The token limit and the two attempts are the same as for any strike. The model makes a new forecast.
4. `TEXTBOOK TOWER`, and a model that fails to send a usable new strike twice, hit the middle of the tower's width at a height of 1.40 m on the side next to the first one: the direction of the first strike, rounded to the nearest of 0°, 90°, 180° and 270°, plus 90°.
5. All rematch strikes of a round are collected before any rematch is tested. The three runs and the median are the same as before, and only the new scores count.
6. There is no second rematch. If the new scores are also 60 : 60, the steps below decide.

### Ties

If the scores are equal (at 60 : 60, only after the rematch), these steps are taken in order until one decides:

1. Both towers are tested at half a level above their score, with the same three shifts. A tower holds if it stands in at least two of the three runs. If one holds and the other does not, the one that holds goes through. This step is skipped if both towers survived all 60 levels.
2. Less total stick length (exact, not rounded).
3. Fewer sticks.
4. The higher sum of the three runs.
5. The better (lower) place in the draw.

### Default strike

Direction 0, height 1.40 m (the middle of the allowed zone), aimed at the middle of the tower's width at the height of the ball. `TEXTBOOK TOWER` always uses it, except in a rematch. So does a model that fails to send a usable strike twice.

### Missing towers

A model that fails to send a usable tower twice has no tower and loses its first duel. Its opponent goes through without a test and is not asked for a strike. If both towers of a duel are missing, the next opponent goes through without a test.

## Forecasts

With its strike, a model names the level at which the tower will fall and gives its reason in one sentence of up to 25 words. With its tower, it names the tower's weak spot in the same way. None of this affects the result. A missing or invalid forecast does not use up an attempt: we record it as not given. A longer sentence is recorded as it is.

## Answers

- Limits, reasoning included: 64,000 output tokens for the tower, 32,000 for a strike, the same for every model. The prompts tell the models to leave tokens for the answer.
- Two attempts for each task. An answer that breaks a rule, has no readable JSON, or reaches the token limit before the JSON is complete is a used attempt. If the JSON was complete before the cut, the answer counts.
- After a finished but unusable answer, the model gets its own answer back with the list of errors. After an answer cut off at the limit, **no model gets any of its text back**, only the message that the answer was cut off.
- If we sent the limit, the provider did not apply it and the model finished by itself, the answer counts. Every such overrun is named in the video or in its description.
- The length of a tower's name is not checked.

## Provider failures

**A provider failure never counts as an attempt, for any model.** The same request is sent again. A provider failure is:

- HTTP 408, 429 or 5xx;
- a timeout or a lost connection;
- an error reported inside the answer (`finish_reason: error`) or a reply with no answer object;
- an answer cut for length by the provider before it reached 98 % of our limit.

An answer that ends at our limit, a refusal, or an empty answer that ended normally is **not** a provider failure.

Up to six tries are made, with growing pauses. If the provider still does not answer, the round waits: the model keeps its attempts and is asked again later. No test starts until every model in the round has had its attempts.

## Money

- The budget for the whole episode is $30. Before each of the four paid rounds (towers, quarter-finals, semi-finals, final) we check what is left of it and the balance of our account. A round starts only if both cover the worst case of the **entire** round: every model using both attempts up to its ceiling, and, for the three rounds of duels, a rematch of every duel on the same terms. Before a rematch the same check is made for the rematch alone. Otherwise the round does not start and a human decides.
- The only exception: a provider failure we were charged for. If the rest of the round no longer fits after it, we stop.
- Before every request, and before every retry, the amount charged to our key is compared with `runs/ledger.json`. If we were charged for an answer that is not in the ledger, we stop and a human decides.

## Did the model find the weak spot?

After the tournament, every tower that was hit by a model's strike is tested on a fixed grid (`grid.py`): heights 1.2, 1.3, 1.4, 1.5 and 1.6 m, eight directions in steps of 45°, and three offsets (left edge, middle, right edge), 120 points at most. Each point is first tested without shifts, and its level is found by bisection. The five lowest points are then tested exactly like a strike in a duel: from Level 1 up, three runs, median. The lowest of these five scores is the level of the tower's weak spot. **The model found the weak spot if the score of its strike is no more than two levels higher.** After a rematch, the second strike is the one we compare. We also publish the share of grid points that were worse than the model's unshifted run. The weak spot a model named for its own tower is tested in the same way. None of this affects the tournament.

## Everything else

Any case these rules do not cover is decided by the human organiser, before the next request is sent, for every model alike, and is written to `LOCK_LOG.md`. This matters most when it concerns Claude: the rules, the engine and the video were made with help from Claude, which is also a contestant.
