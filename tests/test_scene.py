from pathlib import Path

import pytest

from tabletop_comics.scene import SpecError, find_casts, load_scene, panel_prompt


def test_cast_is_found_from_a_nested_scene(campaign: Path):
    assert find_casts(campaign / "scenes" / "tavern.yaml") == [(campaign / "cast.yaml").resolve()]


def test_references_follow_first_appearance_then_style(campaign: Path):
    scene = load_scene(campaign / "scenes" / "tavern.yaml")
    prompt = panel_prompt(scene.cast, scene.panels[0])
    assert [r.name for r in prompt.refs] == ["bram.png", "pip.png", "style.png"]
    assert "Bram from the first image" in prompt.text
    assert "Pip Thistlewick, the halfling rogue from the second image" in prompt.text
    assert "The third image shows the colour palette" in prompt.text


def test_only_boxed_elements_get_layout_tags(campaign: Path):
    scene = load_scene(campaign / "scenes" / "tavern.yaml")
    prompt = panel_prompt(scene.cast, scene.panels[0])
    assert prompt.text.count("<obj_") == 2
    assert "<obj_1> A long wooden table." in prompt.text
    assert "<obj_2> Bram" in prompt.text
    assert [b["desc"] for b in prompt.boxes] == ["A long wooden table.", "Bram"]


def test_multi_character_panels_ask_for_distinct_people(campaign: Path):
    scene = load_scene(campaign / "scenes" / "tavern.yaml")
    assert "Bram and Pip Thistlewick are clearly different people." in panel_prompt(scene.cast, scene.panels[0]).text
    assert "different people" not in panel_prompt(scene.cast, scene.panels[1]).text


def test_look_whitespace_is_collapsed_and_panel_size_overrides_scene(campaign: Path):
    scene = load_scene(campaign / "scenes" / "tavern.yaml")
    assert scene.cast.characters["pip"].look == "freckles, red hood, two daggers"
    assert scene.panels[0].size == (640, 320)
    assert scene.panels[1].size == (512, 512)


def test_unknown_character_is_reported(campaign: Path):
    scene_file = campaign / "scenes" / "bad.yaml"
    scene_file.write_text("panels:\n  - id: x\n    elements:\n      - who: gandalf\n")
    with pytest.raises(SpecError, match="'gandalf' is not in any cast.yaml"):
        load_scene(scene_file)


def test_missing_cast_is_reported(tmp_path: Path):
    scene_file = tmp_path / "scene.yaml"
    scene_file.write_text("panels: []\n")
    with pytest.raises(SpecError, match="no cast.yaml"):
        load_scene(scene_file)


def test_session_cast_adds_guests_and_keeps_the_party(campaign: Path):
    session = campaign / "sessions" / "01"
    (session / "scenes").mkdir(parents=True)
    (session / "refs").mkdir()
    (session / "cast.yaml").write_text(
        "characters:\n"
        "  innkeeper:\n    name: Old Moll\n    ref: refs/moll.png\n    look: grey bun, apron\n"
        "  pip:\n    name: Pip in disguise\n    ref: refs/pip-disguised.png\n    look: fake beard\n"
    )
    scene_file = session / "scenes" / "inn.yaml"
    scene_file.write_text("panels:\n  - id: one\n    elements:\n      - who: innkeeper\n      - who: bram\n      - who: pip\n")
    scene = load_scene(scene_file)
    characters = scene.cast.characters
    assert characters["innkeeper"].ref == (session / "refs" / "moll.png").resolve()
    assert characters["bram"].ref == (campaign / "refs" / "bram.png").resolve()
    assert characters["pip"].name == "Pip in disguise"
    assert scene.cast.style_refs == [(campaign / "refs" / "style.png").resolve()]
    assert scene.cast.root == session.resolve()


def test_guests_of_one_session_are_unknown_in_another(campaign: Path):
    first = campaign / "sessions" / "01"
    first.mkdir(parents=True)
    (first / "cast.yaml").write_text("characters:\n  moll:\n    name: Moll\n    ref: moll.png\n    look: apron\n")
    other = campaign / "sessions" / "02" / "scenes"
    other.mkdir(parents=True)
    (other / "s.yaml").write_text("panels:\n  - elements:\n      - who: moll\n")
    with pytest.raises(SpecError, match="'moll' is not in any cast.yaml"):
        load_scene(other / "s.yaml")


def test_props_get_a_reference_but_are_not_people(campaign: Path):
    (campaign / "cast.yaml").write_text((campaign / "cast.yaml").read_text() + (
        "props:\n  cart:\n    name: the red cart\n    ref: refs/cart.png\n    look: two wheels, red paint\n"))
    scene_file = campaign / "scenes" / "ride.yaml"
    scene_file.write_text("panels:\n  - id: one\n    elements:\n      - who: cart\n      - who: pip\n")
    scene = load_scene(scene_file)
    prompt = panel_prompt(scene.cast, scene.panels[0])
    assert prompt.refs[0] == (campaign / "refs" / "cart.png").resolve()
    assert "the red cart from the first image: two wheels, red paint." in prompt.text
    assert "different people" not in prompt.text


def test_panels_with_people_take_poses_from_the_description(campaign: Path):
    scene = load_scene(campaign / "scenes" / "tavern.yaml")
    assert "the camera angle and where each person looks come from this description" in panel_prompt(scene.cast, scene.panels[1]).text


def test_the_shot_comes_before_the_setting(tmp_path: Path):
    (tmp_path / "cast.yaml").write_text("style: {prompt: Inked comic.}\ncharacters: {}\n")
    (tmp_path / "s.yaml").write_text(
        "setting: A muddy road.\npanels:\n  - shot: Wide shot from the roadside.\n    elements:\n      - describe: A wagon.\n"
    )
    scene = load_scene(tmp_path / "s.yaml")
    text = panel_prompt(scene.cast, scene.panels[0]).text
    assert text.index("Wide shot from the roadside.") < text.index("A muddy road.")


def test_a_draft_prompt_names_no_reference_images(campaign: Path):
    scene = load_scene(campaign / "scenes" / "tavern.yaml")
    prompt = panel_prompt(scene.cast, scene.panels[0], with_refs=False)
    assert prompt.refs == []
    assert "Bram: bald, huge axe." in prompt.text
    assert " image" not in prompt.text and "character sheet" not in prompt.text

