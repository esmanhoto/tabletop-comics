# tabletop-comics

Turn moments from your tabletop RPG sessions into comic pages.

The art can come from anywhere. **Bring your own images** (from an artist, a hosted image model or your
own drawings), or **generate them locally** with [ComfyUI](https://github.com/Comfy-Org/ComfyUI). Either
way, the tool lays out the page and letters it: panel grid, speech balloons, captions and sound effects.
The art never needs to contain text or panel borders.

```
your images ─────────────────────────────┐
                                         ▼
cast.yaml + scene.yaml ──generate──▶ candidates/…/s1.png    page.yaml ──page──▶ page.png (+ book.pdf)
(optional, experimental)
```

Local generation works for staging and for keeping characters consistent, but in our tests it could not
match a specific art style closely enough. See [What we found](#what-we-found) before you invest time
in it.

## Install

You need **Python 3.13** and [uv](https://docs.astral.sh/uv/).

```bash
git clone <this repo> && cd tabletop-comics
uv sync
uv run tabletop-comics --help
```

ComfyUI and model weights are only needed for [local generation](#generate-locally-experimental).

## Your campaign folder

Keep your campaign in its own folder, outside this repository: your players' characters and your
session art are yours, not the project's. [`examples/campaign`](examples/campaign) shows the layout:

```
my-campaign/
  cast.yaml          the style and the recurring characters, with a reference image each
  refs/              character sheets and a style reference
  sessions/
    01-the-gilded-flagon/
      cast.yaml      guests of this session only: the innkeeper, a rival…
      art/           your own images for this session (any name; pages point to them)
      scenes/*.yaml  what happens, panel by panel (for local generation)
      candidates/    generated images, written by `generate`
      pages/*.yaml   page layouts with balloons, rendered by `page`
```

Paths inside a file are relative to that file's folder.

## Describing a panel

Whatever draws the art, a panel description works best written like a shot a camera could take. This
is what made the difference in our tests, with every model we tried:

- **Camera first:** how close it is, where it stands, how high, and which way anything moving travels
  across the picture ("the wagon comes towards us at an angle, from the back left to the front right").
- **Block every figure:** how far from the camera, where in the frame, which way they face, what they
  look at and one concrete gesture. Nobody looks at the viewer unless the moment asks for it.
- **Stage in depth, not in rows:** put groups in planes (nearest, middle, far), each further plane
  smaller, instead of lining people up across the frame.
- **Ground every figure:** say what they sit or stand on and what hides part of them ("on a sack
  behind the side rail, which hides him below the chest").
- **Put held objects in visible hands,** and give everyone else's hands a pose of their own, or the
  model moves the object to the nearest visible hands.
- **Say it positively:** "faces forward" rather than "not sideways".

## Getting the art

### Bring your own images

Put the images in the session's `art/` folder and point page panels at them (see
[Pages and lettering](#pages-and-lettering)). A few habits make them easy to lay out:

- **Make every image in one format,** such as 3:2 landscape, and decide the page layout once a
  session's images exist. The page crops each image to its slot, so one picture can fill a wide strip
  or a half-width panel.
- **Keep a safe area:** faces, hands and the key action in the middle, sky, ground or walls at the
  edges, and some open background near the top for balloons.
- **Ask for portrait only for a truly tall shot,** like a leap or a tower; it goes in a tall slot.

When the images come from a hosted image model, these worked well for us:

- One project or conversation per session, with a standing instruction: the art style, "no text,
  balloons, borders or panel frames", and the image format.
- Attach the style reference and the character sheets of everyone in the panel to every message,
  rather than trusting the conversation to remember them.
- Describe a minor character in full the first time they appear; afterwards, attach the image where
  they first appeared and say which figure they are.
- When a character is seen from behind, describe their sheet's back view, or the model fills in from
  other parts of the sheet.
- Ask for corrections as "change only this, keep everything else the same".

Check the terms of the tool you use for what you may do with the images.

### Generate locally (experimental)

`generate` asks ComfyUI for several candidate images per panel, using your character sheets as
reference images, from the cast and scene files below.

**What you need:**

- **ComfyUI**, running locally (or anywhere you can reach over HTTP). See its
  [install guide](https://github.com/Comfy-Org/ComfyUI#installing). On Apple Silicon a manual install
  with PyTorch works.
- **An image-editing model that accepts reference images.** Two are supported:

  | `render.model` | Files (put them in `ComfyUI/models/…`) | License | Notes |
  |---|---|---|---|
  | `flux3-klein` (default) | `diffusion_models/flux3-image-klein-bf16.safetensors`, `text_encoders/qwen3vl_4b_bf16.safetensors`, `vae/flux3-vae.safetensors` (the repo's `vae/flux2-vae.safetensors`, renamed) from [black-forest-labs/flux-3-image-klein-comfy](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy) | FLUX Kommunity License (non-commercial, or businesses under US$5M revenue) | Best character consistency; understands layout boxes |
  | `flux2-klein-4b` | `diffusion_models/flux-2-klein-4b.safetensors` from [black-forest-labs/FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), `text_encoders/qwen_3_4b.safetensors` and `vae/flux2-vae.safetensors` from Comfy-Org | Apache 2.0 | About 4× faster; flatter, bolder drawing; ignores layout boxes and stages crowds poorly |

  Model weights are not part of this project. Check each model's license for how you may use what it
  makes.

#### `cast.yaml`

```yaml
render:
  model: flux3-klein     # or flux2-klein-4b
  steps: 8               # flux3-klein: BFL recommends 16; 8 is about twice as fast
  ref_mp: 0.5            # size reference images are shrunk to, in megapixels

style:
  prompt: >
    A dark fantasy comic book panel in the style of 1990s American comics, heavy black ink outlines…
  refs: [refs/style.png] # optional: art whose palette, lighting and texture to follow

characters:
  pip:
    name: Pip Thistlewick
    role: halfling rogue
    ref: refs/pip.png    # a character sheet works well: turnaround, expressions, outfit
    look: >              # what must never change: colours, hair, clothing, signature items
      freckled face, messy auburn hair, a deep red hooded cloak…
```

A scene uses every `cast.yaml` in its own folder and in the folders above it: the campaign's party plus
the guests of its session. A nearer file wins: it can add characters, replace one (a disguise, a new
outfit) or change the style and render settings. Candidates are written next to the nearest
`cast.yaml`. Things that must look the same in every panel, such as a ship, a wagon or a pet, go under
`props:` with the same fields (no `role`).

Describe every look in the same detail, and list only what is always true. A detail you want gone must
be left out of `look`, and is best also absent from the reference image: the model copies both.

#### `sessions/<session>/scenes/<scene>.yaml`

```yaml
setting: A crowded, smoky tavern lit by candles.
size: [1344, 672]        # default panel size in pixels; about 1 megapixel works best
candidates: 4            # images per panel each time you run generate

panels:
  - id: arm-wrestle
    shot: >                              # optional: the camera, before anything else
      Medium shot at table height from the side of the table, both arm-wrestlers in profile facing each other.
    elements:
      - box: [450, 250, 1000, 750]       # optional: [top, left, bottom, right] on a 0–1000 grid
        describe: A sturdy round wooden table.
      - who: bram
        box: [50, 520, 1000, 1000]
        action: He arm-wrestles across the table, red-faced and straining.
      - who: pip
        box: [150, 0, 1000, 480]
        action: She arm-wrestles him with a bored smirk.
  - id: pip-wink
    size: [832, 832]
    elements:
      - who: pip
        action: Close-up of her face as she winks at the viewer.
```

Give each character in a shared panel a **box**: it keeps two similar-looking characters from
blending into one.

#### Drafts, then a finish

Settle the staging with quick drafts first, then finish the one you approve:

```bash
S=my-campaign/sessions/01-the-gilded-flagon/scenes/tavern.yaml
uv run tabletop-comics generate $S --dry-run                     # check the prompts
uv run tabletop-comics generate $S --panel arm-wrestle --draft   # fast, text only, half size, into drafts/
uv run tabletop-comics generate $S --panel arm-wrestle \
  --from my-campaign/sessions/01-the-gilded-flagon/candidates/tavern/arm-wrestle/drafts/s2.png
```

`--from` starts from the draft's layout and redraws it at full quality with the character sheets as
references; `--strength` (default 0.75) sets how much gets redrawn. Each run adds new seeds after the
ones already in the folder, so nothing is replaced. Open `contact.jpg` in a panel's folder to compare
candidates, or put every panel of a session in one PDF to pick from:

```bash
uv run tabletop-comics review my-campaign/sessions/01-the-gilded-flagon/scenes/*.yaml --out review.pdf
```

Set `--comfy` or `COMFY_URL` if ComfyUI is not at `http://127.0.0.1:8188`.

#### What we found

We tried to reproduce one specific style, a 1990s dark fantasy comic look defined by our own character
and style sheets, on a **MacBook Pro with an Apple M4 Pro (14-core CPU) and 48 GB of unified memory**,
running macOS 26 and ComfyUI with PyTorch on Metal. We scored the style by luminance contrast
against our style sheet, which measures 55.

| What | Result |
|---|---|
| **FLUX 3 Image Klein** (distilled, bf16, Qwen3-VL 4B encoder) | Good staging with layout boxes and good character consistency from the sheets. The drawing stayed close to the model's own detailed, rendered look whatever we wrote: style words and a style reference image changed mood and palette, not line work, flat colour or black shadows (contrast 35–45). Long scene descriptions drowned the style words; short ones reached 55 but lost the staging. |
| **FLUX.2 Klein 4B** (distilled) | Flatter and bolder from the same words (contrast about 65), but it ignores layout boxes and stages scenes poorly. |
| **BFL's FLUX 3 prompt upsampler** (Qwen 3.5 9B) | No visible gain in an A/B test on the same panels, at about 18 extra minutes per panel, so we removed it from the tool. |
| **A style LoRA on FLUX.2 Klein base 4B**, trained with [mflux](https://github.com/filipstrand/mflux) on 31 crops of our sheets | Trainable on this Mac at about 10 s per step at 768 px (rank 16, peak 39 GB), so about 4 hours for 1,500 steps. We stopped after the speed test. mflux could not train FLUX 3 Klein. |

Times on that machine with FLUX 3 Klein: a draft (8 steps, half size, no references) took 40 to 55
seconds; a full-size panel took from under 2 minutes (8 steps, one character sheet) to about 11 minutes
(16 steps, several character sheets).

In the end we made our session's panels in ChatGPT, given the same style and character sheets and
the same shot-by-shot descriptions. It matched the style, kept the characters and followed the staging,
with a correction or two on a few panels. We use this tool for the page layout and lettering.

## Pages and lettering

```yaml
size: [1600, 2400]     # pixels; also margin (60), gutter (24), border (4)
lettering:             # all optional
  font_size: 20         # balloons; defaults to 1.25% of the page width
  caption_size: 22      # captions; defaults to 1.1 × font_size
  uppercase: true
  ink: "#151112"        # outlines and text
  balloon_fill: "#ece2c5"
  caption_fill: "#e6d3a3"
  grain: 0.07           # paper texture in balloons and captions; 0 for flat colour

rows:
  - height: 1          # relative row height
    panels:
      - width: 1       # relative panel width in the row
        image: ../art/arm-wrestle.png
        focus: [0.5, 0.4]   # what to keep in view when the panel crops the image
        zoom: 1.0
        balloons:
          - caption: The Gilded Flagon, later that night...
            at: top-left               # or top-right, bottom-left, bottom-right, or [x, y]
          - speech: Nobody beats Bram Ironside!
            at: [0.78, 0.15]           # balloon centre, as fractions of the panel
            tail: [0.82, 0.4]          # the speaker's mouth
            width: 0.3                 # wrap width, as a fraction of the panel
            aspect: 2                  # optional: width ÷ height; lower is rounder
          - speech: Psst... the cellar.
            style: whisper             # dashed outline; or shout: a spiky burst
            at: [0.2, 0.2]
            tail: [0.3, 0.5]
          - sfx: Creak!
            at: [0.5, 0.85]
            rotate: -6
      - note: Bram stares at his empty hand   # no image yet: a grey placeholder
  - height: 2
    panels:
      - image: ../art/leap.png       # a tall panel…
      - stack:                       # …beside two panels stacked in the same slot
          - image: ../art/landing.png
          - image: ../art/cheer.png
```

Panels without an `image` render as labelled placeholders, so you can storyboard a page before you
have the art. A row without panels leaves a blank band.

A balloon fits itself around its lines. To shape it, break the lines yourself with a YAML block, short
lines at the top and bottom and the longest in the middle:

```yaml
          - speech: |-
              Nobody beats
              Bram Ironside at
              arm-wrestling!
```

[Laying out and lettering a page](docs/layout-and-lettering.md) collects what we learned about grids,
crops, lettering sizes, balloon placement, tails and sound effects.

```bash
uv run tabletop-comics page my-campaign/sessions/01-the-gilded-flagon/pages/*.yaml --pdf my-campaign/session-01.pdf
```

## Development

```bash
uv run pytest
```

## License

The code is MIT licensed (see [LICENSE](LICENSE)). The bundled fonts are under the SIL Open Font
License (see `src/tabletop_comics/fonts/`): Kalam for dialogue, IM Fell English SC for captions and
Bangers for sound effects.
