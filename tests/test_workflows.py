import json

from tabletop_comics.workflows import Render, flux2_klein_4b, flux3_klein


def render(**overrides) -> Render:
    values = dict(prompt="<obj_1> A cat. <obj_2> A dog.", refs=["a.png", "b.png"], width=640, height=320,
                  seed=5, steps=8, ref_mp=0.5, prefix="test",
                  boxes=[{"bbox": [0, 0, 500, 500], "desc": "cat"}, {"bbox": [500, 500, 1000, 1000], "desc": "dog"}])
    values.update(overrides)
    return Render(**values)


def test_flux3_wires_every_reference_into_the_sampler():
    wf = flux3_klein(render())
    refs = wf["refs"]["inputs"]
    assert refs["images.image0"] == ["load0", 0] and refs["images.image1"] == ["load1", 0]
    assert refs["resolution.megapixels"] == 0.5
    assert wf["sample"]["inputs"]["positive"] == ["refs", 0]
    assert wf["sample"]["inputs"]["seed"] == 5 and wf["sample"]["inputs"]["steps"] == 8


def test_flux3_appends_the_layout_table():
    text = flux3_klein(render())["pos"]["inputs"]["text"]
    table = json.loads(text[text.index("[{"):])
    assert table == [{"id": "obj_1", "bbox": [0, 0, 500, 500], "desc": "cat"}, {"id": "obj_2", "bbox": [500, 500, 1000, 1000], "desc": "dog"}]


def test_flux3_without_references_samples_from_the_text_alone():
    wf = flux3_klein(render(refs=[], boxes=[]))
    assert "refs" not in wf
    assert wf["sample"]["inputs"]["positive"] == ["pos", 0]
    assert wf["pos"]["inputs"]["text"] == "<obj_1> A cat. <obj_2> A dog."


def test_flux2_drops_layout_tags_it_cannot_read():
    wf = flux2_klein_4b(render())
    assert wf["pos"]["inputs"]["text"] == "A cat. A dog."
    assert wf["guider"]["inputs"]["positive"] == ["rpos1", 0]

