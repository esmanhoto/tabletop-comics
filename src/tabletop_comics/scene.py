from dataclasses import dataclass, field
from pathlib import Path

import yaml

CAST_FILE = "cast.yaml"
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"]
POSE_FROM_TEXT = (
    "Poses, the camera angle and where each person looks come from this description, not from the character "
    "sheets."
)
CLOSING = "No text, no speech balloons, no labels, no panel border."


class SpecError(ValueError):
    pass


@dataclass
class Character:
    key: str
    name: str
    role: str
    look: str
    ref: Path
    prop: bool = False


@dataclass
class Cast:
    root: Path
    style_prompt: str
    style_refs: list[Path]
    characters: dict[str, Character]
    model: str = "flux3-klein"
    steps: int | None = None
    ref_mp: float = 0.5


@dataclass
class Element:
    who: str | None = None
    describe: str | None = None
    action: str | None = None
    box: list[int] | None = None
    label: str | None = None


@dataclass
class Panel:
    id: str
    elements: list[Element]
    size: tuple[int, int]
    setting: str
    shot: str | None = None


@dataclass
class Scene:
    path: Path
    cast: Cast
    panels: list[Panel]
    candidates: int = 4

    @property
    def name(self) -> str:
        return self.path.stem


@dataclass
class PanelPrompt:
    text: str
    refs: list[Path]
    boxes: list[dict] = field(default_factory=list)


def find_casts(start: Path) -> list[Path]:
    folders = [start.resolve().parent, *start.resolve().parents]
    found = [folder / CAST_FILE for folder in reversed(folders) if (folder / CAST_FILE).is_file()]
    if not found:
        raise SpecError(f"no {CAST_FILE} found in {start.parent} or any folder above it")
    return found


def _require(data: dict, key: str, where: str):
    if key not in data or data[key] in (None, ""):
        raise SpecError(f"{where}: missing '{key}'")
    return data[key]


def load_cast(paths: list[Path]) -> Cast:
    style_prompt, style_refs, render, characters = "", [], {}, {}
    for path in paths:
        data = yaml.safe_load(path.read_text()) or {}
        folder = path.resolve().parent
        style = data.get("style") or {}
        if "prompt" in style:
            style_prompt = " ".join(str(style["prompt"]).split())
        if "refs" in style:
            style_refs = [folder / ref for ref in style["refs"]]
        render.update(data.get("render") or {})
        for section in ("characters", "props"):
            for key, entry in (data.get(section) or {}).items():
                where = f"{path}: {section}.{key}"
                characters[key] = Character(
                    key=key,
                    name=_require(entry, "name", where),
                    role=entry.get("role", ""),
                    look=" ".join(str(_require(entry, "look", where)).split()),
                    ref=folder / _require(entry, "ref", where),
                    prop=section == "props",
                )
    return Cast(
        root=paths[-1].resolve().parent,
        style_prompt=style_prompt,
        style_refs=style_refs,
        characters=characters,
        model=render.get("model", "flux3-klein"),
        steps=render.get("steps"),
        ref_mp=float(render.get("ref_mp", 0.5)),
    )


def load_scene(path: Path) -> Scene:
    cast = load_cast(find_casts(path))
    data = yaml.safe_load(path.read_text()) or {}
    setting = " ".join(str(data.get("setting", "")).split())
    default_size = tuple(data.get("size", [1344, 672]))
    panels = []
    for i, entry in enumerate(_require(data, "panels", path.name)):
        where = f"{path.name}: panel {entry.get('id', i + 1)}"
        elements = []
        for element in _require(entry, "elements", where):
            who = element.get("who")
            if who and who not in cast.characters:
                raise SpecError(f"{where}: '{who}' is not in any {CAST_FILE} above this scene (known: {', '.join(cast.characters)})")
            if not who and not element.get("describe"):
                raise SpecError(f"{where}: each element needs 'who' or 'describe'")
            elements.append(Element(
                who=who,
                describe=_clean(element.get("describe")),
                action=_clean(element.get("action")),
                box=element.get("box"),
                label=element.get("label"),
            ))
        panels.append(Panel(
            id=str(entry.get("id", i + 1)),
            elements=elements,
            size=tuple(entry.get("size", default_size)),
            setting=_clean(entry.get("setting")) or setting,
            shot=_clean(entry.get("shot")),
        ))
    return Scene(path=path.resolve(), cast=cast, panels=panels, candidates=int(data.get("candidates", 4)))


def _clean(text: str | None) -> str | None:
    return " ".join(str(text).split()) if text else None


def _join_names(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def panel_prompt(cast: Cast, panel: Panel, with_refs: bool = True) -> PanelPrompt:
    in_panel = list(dict.fromkeys(e.who for e in panel.elements if e.who))
    refs = [cast.characters[key].ref for key in in_panel] + cast.style_refs if with_refs else []
    if len(refs) > len(ORDINALS):
        raise SpecError(f"panel {panel.id}: at most {len(ORDINALS)} reference images, got {len(refs)}")
    ordinal = {key: ORDINALS[i] for i, key in enumerate(in_panel)}

    parts = [cast.style_prompt]
    if with_refs:
        for i in range(len(cast.style_refs)):
            parts.append(f"The {ORDINALS[len(in_panel) + i]} image shows the colour palette, lighting and texture to follow.")
    if panel.shot:
        parts.append(panel.shot)
    if panel.setting:
        parts.append(panel.setting)

    boxes = []
    for element in panel.elements:
        tag = ""
        if element.box:
            tag = f"<obj_{len(boxes) + 1}> "
            boxes.append({"bbox": element.box, "desc": element.label or _box_label(cast, element)})
        if element.who:
            c = cast.characters[element.who]
            who = f"{c.name}, the {c.role}" if c.role else c.name
            source = f" from the {ordinal[element.who]} image" if with_refs else ""
            text = f"{who}{source}: {c.look}."
            if element.action:
                text += f" {element.action}"
        else:
            text = element.describe
            if element.action:
                text += f" {element.action}"
        parts.append(tag + text)

    people = [cast.characters[k].name for k in in_panel if not cast.characters[k].prop]
    if len(people) > 1:
        parts.append(f"{_join_names(people)} are clearly different people.")
    if people and with_refs:
        parts.append(POSE_FROM_TEXT)
    parts.append(CLOSING)
    return PanelPrompt(" ".join(p for p in parts if p), refs, boxes)


def _box_label(cast: Cast, element: Element) -> str:
    if element.who:
        return cast.characters[element.who].name
    return element.describe[:80]
