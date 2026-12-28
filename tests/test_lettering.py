import math

import pytest

from tabletop_comics.lettering import balloon_outline, fit_ellipse


def inside(rx: float, ry: float, x: float, y: float) -> bool:
    return (x / rx) ** 2 + (y / ry) ** 2 <= 1 + 1e-9


def test_one_line_gets_the_ellipse_around_its_box():
    rx, ry = fit_ellipse([100], 30)
    assert rx == pytest.approx(100 * math.sqrt(2), rel=0.02)
    assert ry == pytest.approx(15 * math.sqrt(2), rel=0.02)


def test_lines_shaped_like_a_diamond_get_a_smaller_balloon_that_still_holds_them():
    half_widths, line_height = [60, 120, 120, 60], 30
    rx, ry = fit_ellipse(half_widths, line_height)
    assert rx * ry < (120 * math.sqrt(2)) * (60 * math.sqrt(2)) * 0.85
    for i, w in enumerate(half_widths):
        for y in (i * line_height - 60, (i + 1) * line_height - 60):
            assert inside(rx, ry, w, y)


def test_an_aspect_trades_width_for_height_and_still_holds_the_lines():
    half_widths, line_height = [60, 85, 85], 22
    snug_rx, _ = fit_ellipse(half_widths, line_height)
    rx, ry = fit_ellipse(half_widths, line_height, aspect=2)
    assert rx / ry == pytest.approx(2)
    assert rx < snug_rx
    for i, w in enumerate(half_widths):
        for y in (i * line_height - 33, (i + 1) * line_height - 33):
            assert inside(rx, ry, w, y)


def tail_bulge(bend: float) -> float:
    tip = (150.0, -150.0)
    outline = balloon_outline(0, 0, 100, 50, "speech", seed=1, tip=tip, bend=bend)
    end = outline.index(tip)
    (ax, ay), (mx, my) = outline[end - 12], outline[end - 6]
    return (tip[0] - ax) * (my - ay) - (tip[1] - ay) * (mx - ax)


def test_a_negative_bend_curves_the_tail_the_other_way_and_zero_draws_it_straight():
    assert tail_bulge(1) * tail_bulge(-1) < 0
    assert tail_bulge(0) == pytest.approx(0, abs=1e-6)
