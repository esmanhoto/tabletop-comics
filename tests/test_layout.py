from PIL import Image

from tabletop_comics.layout import Rect, fit_cover, page_rects, split


def test_split_fills_the_length_with_gutters_between():
    spans = split(10, 100, [1, 1, 2], 5)
    assert spans[0][0] == 10
    assert spans[-1][0] + spans[-1][1] == 110
    assert spans[1][0] - (spans[0][0] + spans[0][1]) == 5
    assert abs(spans[2][1] - 2 * spans[0][1]) <= 1


def test_page_rects_respect_margins_and_row_weights():
    rows = page_rects(1000, 1500, 50, 20, [(1, [1, 1]), (2, [1])])
    top, bottom = rows
    assert top[0] == Rect(50, 50, 440, 460)
    assert top[1].x == 510 and top[1].x + top[1].w == 950
    assert bottom[0].y == 530 and bottom[0].y + bottom[0].h == 1450


def test_a_row_without_panels_leaves_a_blank_band():
    rows = page_rects(1000, 1500, 50, 20, [(1, []), (2, [1])])
    assert rows[0] == []
    assert rows[1][0].y == 50 + 460 + 20


def test_fit_cover_fills_the_panel_and_honours_the_focus():
    image = Image.new("RGB", (200, 100), "white")
    image.paste((255, 0, 0), (0, 0, 100, 100))
    left = fit_cover(image, 100, 100, focus=(0.0, 0.5))
    right = fit_cover(image, 100, 100, focus=(1.0, 0.5))
    assert left.size == right.size == (100, 100)
    assert left.getpixel((50, 50)) == (255, 0, 0)
    assert right.getpixel((50, 50)) == (255, 255, 255)
