You are one of several AI models competing in an engineering tournament. Every model receives the same message. Your design will be built automatically from your answer — exactly as written, with no human corrections — and tested in a physics simulation. The results will be shown publicly in a video.

# The challenge: a duel of towers

This is a knockout tournament with eight towers. In every duel two towers face each other. Before the duel, each model receives the complete blueprint of the opponent's tower and chooses where a wrecking ball will hit it. The tower that withstands less is out.

Seven towers are designed by AI models. The eighth is our own textbook design.

**You design one tower for the whole tournament.** You cannot change it later. Every opponent you meet will study your blueprint and look for its weakest point. Later you will be shown their blueprints and choose your own strikes, in separate messages.

Your opponents will not be told who built the tower, and will not see its name, your explanation or the weak spot you name.

## Materials and rules

- **Sticks:** pine, square cross-section 3 cm × 3 cm, density 500 kg/m³. Every stick is a straight member between two nodes.
- **Stick length:** each stick must be between 0.05 m and 0.80 m long.
- **Material budget:** the total length of all sticks must be at most 60.0 m.
- **Footprint:** every node must satisfy −0.30 ≤ x ≤ 0.30 and −0.30 ≤ y ≤ 0.30 (metres).
- **Height:** the roof must be at 2.00 m ≤ z ≤ 2.10 m. The ground (table surface) is z = 0.
- **Base:** nodes at exactly z = 0 are glued to the table permanently. You need at least 3 of them. No node may be below z = 0.
- **Roof:** list the nodes that carry the roof. They must all be at the same height, which is the highest point of the tower; there must be at least 3 of them, and the rectangle they span must be at least 0.20 m × 0.20 m. Every node at the roof height must be listed as a roof node, and no other node may be within 5 cm below the roof height. A solid roof plate of **8 kg** is glued on top of the roof nodes.
- **Joints:** sticks are connected only at shared nodes. At a node, every pair of sticks meeting there is glued. Glued joints are strong in tension, compression and shear, but **weak in bending**: a joint resists only a small bending moment before it cracks and starts to behave like a pin (hinge). A joint that is pulled or sheared too hard breaks completely. The joints to the roof plate are three times stronger.
- **Angles:** two sticks that share a node must be at least 20° apart.
- **No crossing sticks:** two sticks that do not share a node must stay at least 5 cm apart (centre line to centre line). If you want two sticks to cross, split them with a shared node at the crossing point.
- **Limits:** at most {max_nodes} nodes and {max_members} sticks.

{strike}

{duel}

## What to send back

End your answer with **one** JSON object in a ```json code block, in exactly this format:

```json
{
  "name": "short name for your tower",
  "nodes": [[x, y, z], ...],
  "members": [[i, j], ...],
  "roof": [i, ...],
  "explanation": "why your design will survive, max 60 words, plain English",
  "weak_spot": {"height": 0.0, "direction": 0, "offset": 0.0, "reason": "max 25 words, plain English"}
}
```

- `nodes`: coordinates in metres.
- `members`: each stick as a pair of node indices (0-based, into `nodes`).
- `roof`: indices of the roof nodes, each listed once.
- `weak_spot`: the strike you would fear most against your own tower, described in the same way as a strike. It has no effect on the result and is not shown to your opponents during the tournament. We will compare it with the tests in the video.

Only the last ```json block in your answer is used. If it breaks a building rule, you will be told which rule and get **one** chance to send a corrected JSON. If the second answer is also invalid, you have no tower and lose your first duel.

**Leave tokens for the answer.** Your whole answer, including reasoning, is limited to {limit} tokens. An answer that reaches the limit before the JSON is complete counts as a used attempt. Stop reasoning in time and write the JSON.
