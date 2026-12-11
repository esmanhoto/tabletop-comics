---
name: panel-direction
description: Direct a tabletop-comics panel like a film shot before it is drawn, whether by a hosted image model such as ChatGPT or locally with FLUX Klein. Use when writing or revising any panel in a scene YAML, and whenever a generated panel came back with the wrong camera, facing, blocking or style.
---

# Directing a panel

Image models are trained on full scene captions, so write each panel as one shot a camera could take,
never as a list of characters with actions attached.

1. **One beat.** Say in one sentence what happens and what the reader should feel. If it takes two
   sentences, it is two panels.
2. **Place the camera first, in screen terms.** In the panel's `shot`: shot size (wide, medium, close),
   where the camera stands relative to the action, its height, and which way anything moving travels
   across the picture ("rolls towards the viewer and to the right"). Name what the viewer sees, never a
   character's own left or right.
3. **Travel and facing go together.** People face the way they walk or ride. To show riders' faces, bring
   the vehicle towards the viewer at an angle; seen flat from the side or moving away, its riders look
   seated sideways or turned away.
4. **Block every figure.** For each one: depth (foreground, middle, back), where in the frame, which way
   the body faces the camera (front three-quarter, profile facing right, back to us), what they look at,
   and one concrete gesture. Say how they relate in full sentences: who listens to whom, who faces whom.
   Nobody looks at the viewer unless the beat asks for it.
   Ground every figure: name what they sit or stand on and what in front of them hides part of their body
   ("on a sack behind the side rail, which hides him below the chest"). Never place a box in front of
   another figure where the set leaves no room, or the model invents a floor for it.
   Stage in depth, never in rows: put groups in planes (nearest, middle, far), each further plane smaller
   and less detailed, so people are not lined up side by side across the frame.
   Put every held object in hands that are in view, and give the other figures' hands a pose of their own
   (arms folded, hands on knees), or the model moves the object to the nearest visible hands.
5. **Identity short, staging long.** A character from a sheet gets a name, an image and a look in one
   clause; spend the rest of the words on pose, eyeline and placement. Expressions belong in the panel,
   never in `look`.
6. **Words first for minor figures and props.** Describe them in full the first time they appear. With a
   hosted model, attach the panel where they first appeared when they return. Locally, use reference
   images only for art the user supplied: a reference made by the model drags every panel towards its
   own rendering.
7. **Say it positively.** Models follow what is named, and Klein has no negative prompt at all:
   "simplified inked faces" rather than "not a photo", "everyone faces forward" rather than "nobody sits
   sideways".
8. **Boxes agree with the words.** Draw them from the shot, overlap them where figures overlap, and check
   every left, right, front and back in the text against them.
9. **A reference shot gives staging only.** When the user shows an image of how a panel should look, copy
   its camera, travel direction and placement into the words; use it as an image input only if asked.
10. **Check, then ask.** Read the panel against the user's taste log (hands on weapons, scale, faces
    covered, everyone facing the camera, painterly drift), fix what they would reject, then show them the
    description and wait for their go-ahead before generating.
