import io
import re
from pathlib import Path

import pytest
from PIL import Image

from tabletop_comics import generate as generate_module
from tabletop_comics.comfy import Result
from tabletop_comics.generate import candidate_sheet, contact_sheet, draft_size, generate, next_seeds, review_pdf
from tabletop_comics.scene import SpecError, load_scene


class FakeComfy:
    def __init__(self, url: str):
        self.uploads: list[Path] = []
        self.queued: list[dict] = []

    def upload(self, path: Path) -> str:
        self.uploads.append(path)
        return f"tabletop-comics/{path.name}"

    def queue(self, workflow: dict) -> str:
        self.queued.append(workflow)
        return f"job{len(self.queued)}"

    def wait(self, prompt_ids):
        for prompt_id in prompt_ids:
            buffer = io.BytesIO()
            Image.new("RGB", (64, 32), "purple").save(buffer, format="PNG")
            yield Result(prompt_id, [buffer.getvalue()], 1.0)


def test_next_seeds_continue_after_existing_candidates(tmp_path: Path):
    for seed in (3, 7):
        Image.new("RGB", (8, 8)).save(tmp_path / f"s{seed}.png")
    (tmp_path / "notes.png").write_bytes(b"")
    assert next_seeds(tmp_path, 2) == [8, 9]
    assert next_seeds(tmp_path / "missing", 2) == [1, 2]


def test_generate_writes_candidates_prompt_and_contact_sheet(campaign: Path, monkeypatch):
    fake = FakeComfy("http://fake")
    monkeypatch.setattr(generate_module, "Comfy", lambda url: fake)
    written = generate(load_scene(campaign / "scenes" / "tavern.yaml"), ["duel"], None, "http://fake", log=lambda _: None)
    folder = campaign / "candidates" / "tavern" / "duel"
    assert written == [folder / "s1.png", folder / "s2.png"]
    assert (folder / "contact.jpg").is_file()
    assert "Bram from the first image" in (folder / "prompt.txt").read_text()
    assert [p.name for p in fake.uploads] == ["bram.png", "pip.png", "style.png"]
    assert [wf["sample"]["inputs"]["seed"] for wf in fake.queued] == [1, 2]
    assert fake.queued[0]["latent"]["inputs"]["width"] == 640



def test_drafts_render_without_references_at_half_size(campaign: Path, monkeypatch):
    fake = FakeComfy("http://fake")
    monkeypatch.setattr(generate_module, "Comfy", lambda url: fake)
    written = generate(load_scene(campaign / "scenes" / "tavern.yaml"), ["duel"], 3, "http://fake", log=lambda _: None, draft=True)
    assert written[0] == campaign / "candidates" / "tavern" / "duel" / "drafts" / "s1.png"
    assert fake.uploads == []
    assert all("refs" not in wf for wf in fake.queued)
    assert fake.queued[0]["sample"]["inputs"]["steps"] == 8


def test_draft_size_keeps_the_shape_at_half_a_megapixel():
    assert draft_size((1536, 768)) == (992, 496)
    assert draft_size((512, 512)) == (512, 512)


def test_finishing_redraws_the_draft_with_the_sheets_as_references(campaign: Path, monkeypatch):
    fake = FakeComfy("http://fake")
    monkeypatch.setattr(generate_module, "Comfy", lambda url: fake)
    draft = campaign / "draft.png"
    Image.new("RGB", (64, 32)).save(draft)
    generate(load_scene(campaign / "scenes" / "tavern.yaml"), ["duel"], 1, "http://fake", log=lambda _: None,
             base=draft, strength=0.7)
    workflow = fake.queued[0]
    assert [p.name for p in fake.uploads] == ["bram.png", "pip.png", "style.png", "draft.png"]
    assert workflow["latent"]["class_type"] == "VAEEncode"
    assert workflow["init_scaled"]["inputs"]["width"] == 640
    assert workflow["sample"]["inputs"]["denoise"] == 0.7
    assert "draft" not in workflow["pos"]["inputs"]["text"]


def test_finishing_needs_one_panel(campaign: Path):
    with pytest.raises(SpecError, match="--panel"):
        generate(load_scene(campaign / "scenes" / "tavern.yaml"), None, 1, "http://fake", base=campaign / "draft.png")


def _candidates(folder: Path, size: tuple[int, int], count: int) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for seed in range(1, count + 1):
        Image.new("RGB", size, "white").save(folder / f"s{seed}.png")


def test_contact_sheet_puts_wide_candidates_two_per_row(tmp_path: Path):
    _candidates(tmp_path, (200, 100), 3)
    sheet = Image.open(contact_sheet(tmp_path))
    tile = (1800 - 12) // 2
    assert sheet.height == 2 * (48 + tile // 2 + 12) - 12


def test_candidate_sheet_puts_tall_candidates_in_one_row(tmp_path: Path):
    _candidates(tmp_path, (80, 100), 4)
    sheet = candidate_sheet(tmp_path, title="tavern · duel")
    tile = (1800 - 3 * 12) // 4
    assert sheet.height == 72 + 48 + round(100 * tile / 80)


def test_review_has_one_page_per_panel_with_candidates(campaign: Path):
    _candidates(campaign / "candidates" / "tavern" / "duel", (64, 32), 2)
    _candidates(campaign / "candidates" / "tavern" / "solo", (64, 64), 3)
    out = review_pdf([load_scene(campaign / "scenes" / "tavern.yaml")], campaign / "review.pdf")
    assert len(re.findall(rb"/Type\s*/Page\b(?!s)", out.read_bytes())) == 2


def test_review_without_candidates_is_reported(campaign: Path):
    with pytest.raises(SpecError, match="no candidates yet"):
        review_pdf([load_scene(campaign / "scenes" / "tavern.yaml")], campaign / "review.pdf")
