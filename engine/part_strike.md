## The wrecking ball

- The ball is 0.70 m in diameter, has a mass of 10 kg and swings on a 6 m cable. At the lowest point of its swing it moves horizontally, and that point is exactly where it first touches the tower, so it always hits at full speed.
- A strike is described by three numbers:
  - `height`: height of the centre of the ball at the moment of impact, from 1.20 to 1.60 m.
  - `direction`: where the ball is moving, in degrees from 0 to 360. 0 = towards +y, 90 = towards +x, 180 = towards −y, 270 = towards −x. Any value in between is allowed.
  - `offset`: how far the path of the ball's centre passes to the right of the vertical line x = y = 0, seen along the ball's movement, in metres. Negative = to the left. For direction 0, right is +x; for direction 90, right is −y; in general, right is (cos d, −sin d).
- The ball must be aimed at the tower: at the chosen height, `offset` may not go beyond the outermost sticks on either side (a tolerance of 1.5 cm is allowed).
