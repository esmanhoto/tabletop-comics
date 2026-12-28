from pathlib import Path

import pytest
from PIL import Image

from tabletop_comics.page import render_page, render_pages
from tabletop_comics.scene import SpecError

PAGE = """
size: [800, 1200]
margin: 40
gutter: 20
lettering:
  font_size: 15
rows:
  - panels:
      - image: art.png
        balloons:
          - speech: Hello there
            at: [0.5, 0.3]
            tail: [0.5, 0.8]
          - caption: Meanwhile...
            at: top-left
      - note: a placeholder
        balloons:
          - sfx: Bam!
            at: [0.5, 0.5]
            rotate: 10
"""


@pytest.fixture
def page_file(tmp_path: Path) -> Path:
    Image.new("RGB", (400, 400), (20, 20, 60)).save(tmp_path / "art.png")
    path = tmp_path / "page.yaml"
    path.write_text(PAGE)
    return path


def test_page_renders_at_the_requested_size_with_lettering(page_file: Path):
    page = render_page(page_file)
    assert page.size == (800, 1200)
    first_panel_x = 40 + (800 - 80 - 20) / 2 * 0.5
    balloon_center_y = 40 + (1200 - 80) * 0.3
    assert page.getpixel((round(first_panel_x), round(balloon_center_y - 60))) == (20, 20, 60)
    r, g, b = page.getpixel((round(first_panel_x) - 60, round(balloon_center_y)))
    assert r > 200 and r > b


def test_render_pages_writes_png_and_pdf(page_file: Path, tmp_path: Path):
    written = render_pages([page_file], pdf=tmp_path / "book.pdf")
    assert [p.name for p in written] == ["page.png", "book.pdf"]
    assert all(p.stat().st_size > 0 for p in written)


def test_balloon_without_a_kind_is_reported(page_file: Path):
    page_file.write_text("rows:\n  - panels:\n      - note: x\n        balloons:\n          - text: oops\n")
    with pytest.raises(SpecError, match="balloon 1: needs one of speech, caption, sfx"):
        render_page(page_file)


def test_speech_needs_a_position(page_file: Path):
    page_file.write_text("rows:\n  - panels:\n      - note: x\n        balloons:\n          - speech: hi\n")
    with pytest.raises(SpecError, match="'at' must be \\[x, y\\]"):
        render_page(page_file)


@pytest.mark.parametrize("style, tail", [("speech", 0.3), ("speech", 0.315), ("shout", 0.32)])
def test_a_tail_that_would_not_show_is_reported(page_file: Path, style: str, tail: float):
    page_file.write_text(PAGE.replace("tail: [0.5, 0.8]", f"tail: [0.5, {tail}]\n            style: {style}"))
    with pytest.raises(SpecError, match="panel 1, balloon 1: the tail's tip is inside the balloon"):
        render_page(page_file)


def test_a_short_tail_just_clear_of_its_balloon_renders(page_file: Path):
    page_file.write_text(PAGE.replace("tail: [0.5, 0.8]", "tail: [0.5, 0.33]"))
    render_page(page_file)


@pytest.mark.parametrize("aspect", ["0", "-1", "wide", "true"])
def test_aspect_must_be_a_positive_number(page_file: Path, aspect: str):
    page_file.write_text(PAGE.replace("tail: [0.5, 0.8]", f"tail: [0.5, 0.8]\n            aspect: {aspect}"))
    with pytest.raises(SpecError, match="panel 1, balloon 1: 'aspect' must be a positive number"):
        render_page(page_file)


@pytest.mark.parametrize("bend", ["left", "true"])
def test_bend_must_be_a_number(page_file: Path, bend: str):
    page_file.write_text(PAGE.replace("tail: [0.5, 0.8]", f"tail: [0.5, 0.8]\n            bend: {bend}"))
    with pytest.raises(SpecError, match="panel 1, balloon 1: 'bend' must be a number"):
        render_page(page_file)


def test_a_tail_bent_the_other_way_renders(page_file: Path):
    page_file.write_text(PAGE.replace("tail: [0.5, 0.8]", "tail: [0.7, 0.8]\n            bend: -1"))
    render_page(page_file)


def test_whisper_and_shout_balloons_render(page_file: Path):
    page_file.write_text(
        "rows:\n  - panels:\n      - note: x\n        balloons:\n"
        "          - speech: psst\n            style: whisper\n            at: [0.3, 0.3]\n            tail: [0.4, 0.6]\n"
        "          - speech: run!\n            style: shout\n            at: [0.7, 0.7]\n            tail: [0.5, 0.9]\n"
    )
    assert render_page(page_file).size == (1600, 2400)


def test_unknown_balloon_style_is_reported(page_file: Path):
    page_file.write_text("rows:\n  - panels:\n      - note: x\n        balloons:\n          - speech: hi\n            style: sing\n            at: [0.5, 0.5]\n")
    with pytest.raises(SpecError, match="balloon style must be one of shout, speech, whisper"):
        render_page(page_file)


def test_sound_effects_stay_inside_their_panel(page_file: Path):
    page_file.write_text("margin: 100\nrows:\n  - panels:\n      - note: x\n        balloons:\n          - sfx: Kaboom!\n            at: [1.0, 0.5]\n")
    page = render_page(page_file)
    right_margin = page.crop((page.width - 95, 0, page.width, page.height))
    assert right_margin.getextrema() == ((255, 255), (255, 255), (255, 255))


def test_a_stack_splits_its_slot_into_panels_one_above_the_other(tmp_path: Path):
    Image.new("RGB", (100, 100), (255, 0, 0)).save(tmp_path / "red.png")
    Image.new("RGB", (100, 100), (0, 0, 255)).save(tmp_path / "blue.png")
    path = tmp_path / "page.yaml"
    path.write_text("""
size: [400, 420]
margin: 0
gutter: 20
border: 0
rows:
  - panels:
      - stack:
          - image: red.png
          - image: blue.png
""")
    page = render_page(path)
    assert page.getpixel((200, 100)) == (255, 0, 0)
    assert page.getpixel((200, 210)) == (255, 255, 255)
    assert page.getpixel((200, 320)) == (0, 0, 255)



def test_captions_and_balloons_take_separate_sizes(tmp_path: Path):
    Image.new("RGB", (100, 100), (0, 0, 0)).save(tmp_path / "black.png")

    def lettered_pixels(caption_size: int) -> int:
        path = tmp_path / "page.yaml"
        path.write_text(f"""
size: [800, 600]
margin: 0
border: 0
lettering:
  font_size: 20
  caption_size: {caption_size}
  grain: 0
rows:
  - panels:
      - image: black.png
        balloons:
          - caption: The Gilded Flagon, later that night...
            at: top-left
""")
        return sum(render_page(path).convert("L").histogram()[101:])

    assert lettered_pixels(40) > lettered_pixels(20) * 2


def test_a_1600_wide_page_letters_balloons_at_20_and_captions_at_22_by_default(tmp_path: Path):
    Image.new("RGB", (100, 100), (0, 0, 0)).save(tmp_path / "black.png")

    def render(sizes: str):
        path = tmp_path / "page.yaml"
        path.write_text(f"""
size: [1600, 1200]
lettering:
  grain: 0{sizes}
rows:
  - panels:
      - image: black.png
        balloons:
          - caption: The Gilded Flagon, later that night...
            at: top-left
          - speech: Nobody beats Bram Ironside!
            at: [0.5, 0.5]
            tail: [0.6, 0.8]
""")
        return render_page(path).tobytes()

    assert render("") == render("\n  font_size: 20\n  caption_size: 22")
    assert render("") != render("\n  font_size: 20\n  caption_size: 20")
