# Laying out and lettering a page

What worked, and what didn't, while lettering a first two-page spread with this tool. The numbers are
for a 1600 × 2400 page.

## The art

- Make every image the same shape, such as 3:2 landscape, and keep a safe area: faces, hands and the
  action in the middle, sky, ground or walls at the edges, and open background near the top for
  balloons. Ask for portrait only for a truly tall shot.
- Choose the layout once a session's images exist. Render two or three options and pick one.
- Never size a row to fit an image. Fix the grid first, then crop each image to its slot with `focus`
  (the point to keep in view, as fractions of the image) and `zoom`. If the crop loses something that
  matters, remake the image in the slot's shape rather than bending the grid.
- Odd details in the art, such as a strange puddle, are good places for a balloon.

## The grid

- A margin of 60, gutter of 24 and border of 4 suit a 1600 × 2400 page.
- Choose one base row height and make every row 1, 1.5 or 2 of it; a taller panel includes the gutters
  it spans. Row heights are weights, so writing them in pixels makes this exact.
- Facing pages mirror each other's rows exactly. Start from the page with the most rows and copy its
  heights to the other.
- Column splits line up down the page: if row 1 splits in half, the rows below split on the same line.
- A tall panel beside two smaller ones is a `stack`, so it spans exactly the two rows and the gutter
  between them.
- Rows or splits only a few pixels apart look like mistakes, not choices.

## Sizes

- Balloons at 20 px and captions at 22 px, the defaults on a 1600-wide page. At 30 px, balloons grew
  big enough to swallow faces. The captions' small capitals read smaller than the balloons' hand
  lettering, so they get a little more.
- A balloon fits its text in the smallest oval it can, which makes a three-line balloon wide and
  flat. When its sides cover something worth seeing, give it an `aspect` (width ÷ height) below its
  natural one, such as 2.4 for three lines: it gets narrower and taller. Tighter padding would save
  only a few pixels.
- Sound effects default to three times the balloon size. Scale them with `size` to the noise: 1 for a
  crash, 0.7–0.8 for a shouted command or a crack, 0.5–0.6 for a laugh or a scream from across the
  camp.

## How much text

- Use fewer words than feels natural. A small panel holds at most one caption and two balloons.
- Captions are short and end without a full stop; "..." and "!" are fine. They say what the picture
  can't: when it is, or what just happened.
- Lines really said at the table beat invented ones. Trim them, but keep the speaker's words.
- Break the lines by hand: a break between sentences, and short lines at the top and bottom with the
  longest in the middle, so the balloon fits around a diamond rather than a block.

## Where things go

- Nothing covers a face, a hand or the action. Balloons go over sky, ground, background, or art you'd
  rather hide.
- Read left to right, top to bottom: the first line sits higher or further left, and a reply goes just
  below the line it answers.
- Captions go in a corner where the art is empty: top-left for what opens the panel, a bottom corner
  for a punchline or an outcome. Elsewhere, `at` is the box's top-left corner, so centring one means
  measuring the box; a caption 16 px off centre shows against the gutter above it.
- Leave a visible gap between any two balloons or boxes. Touching looks like an accident.
- The page keeps every balloon inside its panel, pushing it inwards if it would cross the border, so a
  balloon placed near an edge sits further in than its `at` says.

## Tails

- A tail points at the speaker, but its tip stops in the empty space beside the head: never on the
  face, mouth or body. Tails that ran onto the characters were the most common fix.
- Leave the tip room, about half a line clear of the balloon's edge. Any closer and the tail can't
  show, so the page refuses to render and names the balloon. When you move a balloon towards its
  speaker, move the tip with it.
- If the speaker's head is far away, end the tail beside something of theirs that is nearer, such as
  the hand holding an apple, rather than crossing other figures to reach the face.
- If there's no room between a balloon and the speaker's head, leave the tail out: the balloon's
  closeness says who speaks.
- A tail curves on its own. When its tip ends up pointing away from the mouth, `bend: -1` curves it
  the other way, `0` draws it straight and `2` curves it twice as much.
- `whisper` draws a dashed outline. `shout` draws a spiky burst whose tail is one long spike, so its
  tip needs a little more room.

## Sound effects

- Put a sound by its source, not by the nearest face: a scream beside the wrong character reads as
  theirs.
- Colour it when the default yellow would mislead: green for a vine whip, the balloon cream for a quiet
  laugh.
- Tilt it a few degrees, between `rotate: -10` and `10`.
- English comics spell animal and body sounds out: "Neighhh!", "Woof!", "Heh heh!", "Aaargh!", and
  "Snap!" or "Shhwip!" for a whip.

## Checking a page

- Read positions off the panel itself: crop it, draw a line every tenth, and read `at` and `tail` as
  fractions. They are fractions of the panel as cropped, not of the source image.
- Look at the whole spread side by side at reading size, then at each balloon up close.
- Change one thing at a time, and after moving a balloon, check its tail.
