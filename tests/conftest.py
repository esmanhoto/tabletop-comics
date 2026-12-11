from pathlib import Path

import pytest
from PIL import Image

CAST = """
render:
  model: flux3-klein
  steps: 8
style:
  prompt: A gritty comic panel.
  refs: [refs/style.png]
characters:
  pip:
    name: Pip Thistlewick
    role: halfling rogue
    ref: refs/pip.png
    look: >
      freckles, red hood,
      two daggers
  bram:
    name: Bram
    ref: refs/bram.png
    look: bald, huge axe
"""

SCENE = """
setting: A smoky tavern.
size: [640, 320]
candidates: 2
panels:
  - id: duel
    elements:
      - box: [0, 0, 500, 500]
        describe: A long wooden table.
      - who: bram
        box: [100, 500, 1000, 1000]
        action: He roars.
      - who: pip
        action: She grins.
  - id: solo
    size: [512, 512]
    elements:
      - who: pip
"""


@pytest.fixture
def campaign(tmp_path: Path) -> Path:
    (tmp_path / "refs").mkdir()
    for name in ("style", "pip", "bram"):
        Image.new("RGB", (64, 64), "gray").save(tmp_path / "refs" / f"{name}.png")
    (tmp_path / "cast.yaml").write_text(CAST)
    (tmp_path / "scenes").mkdir()
    (tmp_path / "scenes" / "tavern.yaml").write_text(SCENE)
    return tmp_path
