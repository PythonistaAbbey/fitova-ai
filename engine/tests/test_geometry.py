import math

import numpy as np
import pytest
import trimesh
from shapely.geometry import Polygon

from fitova_engine.geometry import (
    angle_below_horizontal_deg, cauchy_perimeter, polyline_length, section_circumference, vertical_distance,
)


def ramanujan(a, b):
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


def test_cylinder_section_matches_analytic():
    m = trimesh.creation.cylinder(radius=10.0, height=50.0, sections=512)
    r = section_circumference(m, [0, 0, 3.0], [0, 0, 1])
    assert r.tape_circumference == pytest.approx(2 * math.pi * 10, rel=1e-3)
    assert r.contour_length == pytest.approx(r.tape_circumference, rel=1e-6)


def test_elliptic_section_matches_ramanujan():
    m = trimesh.creation.cylinder(radius=1.0, height=10.0, sections=1024)
    m.apply_scale([16.0, 11.0, 1.0])  # torso-like 32 x 22 cm cross-section
    r = section_circumference(m, [0, 0, 0], [0, 0, 1])
    assert r.tape_circumference == pytest.approx(ramanujan(16, 11), rel=1e-3)


def test_tape_bridges_concavity():
    poly = Polygon([(0, 0), (10, 0), (10, 10), (6, 10), (5, 3), (4, 10), (0, 10)])
    m = trimesh.creation.extrude_polygon(poly, 5.0)
    r = section_circumference(m, [0, 0, 2.5], [0, 0, 1])
    assert r.contour_length == pytest.approx(poly.length, rel=1e-6)
    assert r.tape_circumference == pytest.approx(40.0, rel=1e-6)  # convex hull is the 10x10 square
    assert r.tape_circumference < r.contour_length


def test_seed_point_excludes_arm_crossing_the_same_plane():
    torso = trimesh.creation.cylinder(radius=15.0, height=40.0, sections=256)
    arm = trimesh.creation.cylinder(radius=4.0, height=40.0, sections=128)
    arm.apply_translation([25.0, 0, 0])
    both = trimesh.util.concatenate([torso, arm])
    r_torso = section_circumference(both, [0, 0, 0], [0, 0, 1], seed_point=[0, 0, 0])
    r_arm = section_circumference(both, [0, 0, 0], [0, 0, 1], seed_point=[25, 0, 0])
    assert r_torso.n_loops == 2
    assert r_torso.tape_circumference == pytest.approx(2 * math.pi * 15, rel=2e-3)
    assert r_arm.tape_circumference == pytest.approx(2 * math.pi * 4, rel=2e-3)


def test_cauchy_perimeter_from_rotating_ellipse_widths():
    a, b = 16.0, 11.0
    yaw = np.arange(0, 360, 15.0)  # 24 frames over a full turn
    th = np.radians(yaw)
    widths = 2 * np.sqrt((a * np.cos(th)) ** 2 + (b * np.sin(th)) ** 2)
    r = cauchy_perimeter(yaw, widths)
    assert r.perimeter == pytest.approx(ramanujan(a, b), rel=5e-3)
    assert r.max_gap_deg == pytest.approx(15.0)


def test_cauchy_rejects_insufficient_angular_coverage():
    with pytest.raises(ValueError, match="gap"):
        cauchy_perimeter([0, 10, 20, 30], [30, 30, 30, 30])


def test_cauchy_square_equals_hull_perimeter():
    # width of a unit square at angle t is |cos t| + |sin t|; perimeter 4
    yaw = np.linspace(0, 180, 181)[:-1]
    t = np.radians(yaw)
    r = cauchy_perimeter(yaw, np.abs(np.cos(t)) + np.abs(np.sin(t)))
    assert r.perimeter == pytest.approx(4.0, rel=1e-3)


def test_linear_helpers():
    assert polyline_length([[0, 0, 0], [3, 4, 0], [3, 4, 12]]) == pytest.approx(17.0)
    assert vertical_distance([0, 100, 5], [3, 20, 0]) == pytest.approx(80.0)
    assert angle_below_horizontal_deg([0, 150, 0], [15, 150 - 15 * math.tan(math.radians(20)), 0]) == pytest.approx(20.0)
