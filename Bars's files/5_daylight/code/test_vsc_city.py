"""Tests for vsc_city.py (Vertical Sky Component and winter sun hours at a shop's street facade).

Run from the repo root:  python -m pytest "Bars's files/5_daylight/code/test_vsc_city.py" -q
Conventions: UTM-like metres, bearings in degrees clockwise from north (0 = facade faces north).
A building part is (ref, floors above ground incl. ground floor, ring of (x, y)); height = ground + 3 m x (floors - 1).
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import integrate

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vsc_city as v  # noqa: E402

EPW = Path(__file__).resolve().parents[3] / "data/ESP_CT_Barcelona.081800_TMYx/ESP_CT_Barcelona.081800_TMYx.epw"


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def own_block():
    """The shop's own building: 10 m wide, behind the facade line y = 0 (the facade faces north)."""
    return ("OWN", 5, box(0, -15, 10, 0))


def vsc_bre_numeric(d, h):
    """Independent reference: double integral of the CIE overcast sky over an infinite wall at distance d, h above
    the reference point. VSC = E_vertical(visible sky) / E_horizontal(whole sky) x 100, L(t) ~ 1 + 2 sin(t)."""
    def f(t, p):                                   # t = altitude, p = azimuth from the facade normal
        return (1 + 2 * math.sin(t)) * math.cos(t) ** 2 * math.cos(p)
    ev, _ = integrate.dblquad(f, -math.pi / 2, math.pi / 2, lambda p: math.atan(h * math.cos(p) / d), lambda p: math.pi / 2)
    return 100 * ev / (7 * math.pi / 3)


# 1 ------------------------------------------------------------------------------------------------------------------
def test_open_sky_is_39_6():
    city = v.City([])
    alpha = v.horizon(city, (0.0, 0.1), 0.0)
    assert alpha.shape == (181,) and np.all(alpha == 0)
    assert v.vsc(alpha) == pytest.approx(39.6, abs=0.05)


# 2 ------------------------------------------------------------------------------------------------------------------
def test_infinite_wall_matches_analytic():
    d, floors, ground = 10.0, 5, 4.0
    h = ground + 3 * (floors - 1) - 1.95                          # 14.05 m above the reference point
    city = v.City([own_block(), ("OPP", floors, box(-20000, d + 0.1, 20000, d + 20.1))])
    alpha = v.horizon(city, (5.0, 0.1), 0.0, own_ref="OWN", ground=ground, radius=5000.0)
    ref = vsc_bre_numeric(d, h)
    assert v.vsc(alpha) == pytest.approx(ref, abs=0.3)
    assert v.vsc_wall(d, h) == pytest.approx(ref, abs=0.05)      # the closed form used in validation
    # BRE rule of thumb: a continuous 25 deg obstruction leaves VSC about 27 %
    assert 26.5 <= vsc_bre_numeric(1.0, math.tan(math.radians(25))) <= 28.0


def test_lidar_wall_of_known_height_matches_analytic():
    """v2 path: wall heights from a LiDAR top grid (cornice), observer on the LiDAR ground grid. A 1 km wall whose
    LiDAR top is 16 m above flat ground at 10 m, 10 m in front of the facade, gives the analytic VSC."""
    x0, y0, gz = 430000.0, 4581000.0, 10.0
    top = np.full((1000, 1000), np.nan, "f4")
    gnd = np.full((1000, 1000), gz, "f4")
    top[:, 410:430] = gz + 16.0                                   # the wall: y 410..430 m in the tile, top 26 m a.s.l.
    top[495:505, 385:400] = gz + 13.0                             # the shop's own building (behind the facade)
    gnd[:, 410:430] = np.nan
    lidar = v.Lidar({(430, 4581): (top, gnd)})
    city = v.City([("OWN", 5, box(x0 + 495, y0 + 385, x0 + 505, y0 + 400)),
                   ("OPP", 1, box(x0, y0 + 410.1, x0 + 1000, y0 + 430.1))])
    H, P75, src = v.edge_heights(city, lidar)
    opp = city.edge_part == 1
    assert np.all(src[opp] == 0) and np.allclose(H[opp], gz + 16.0)     # every wall of it: the cornice, 26 m
    pt = (x0 + 500, y0 + 400.1)
    z = lidar.ground_at(*pt) + 1.95
    assert z == pytest.approx(11.95)
    a = v.horizon(city, pt, 0.0, own_ref="OWN", z=z, heights=H, radius=5000.0)
    assert v.vsc(a) == pytest.approx(v.vsc_wall(10.0, 16.0 - 1.95), abs=0.3)


# 3 ------------------------------------------------------------------------------------------------------------------
def test_wall_behind_facade_has_no_effect():
    city = v.City([own_block(), ("BEHIND", 20, box(-500, -60, 500, -40))])
    alpha = v.horizon(city, (5.0, 0.1), 0.0, own_ref="OWN")
    assert v.vsc(alpha) == pytest.approx(39.6, abs=0.05)


# 4 ------------------------------------------------------------------------------------------------------------------
def test_taller_opposite_building_lowers_vsc():
    def run(floors):
        city = v.City([own_block(), ("OPP", floors, box(-100, 15, 110, 30))])
        return v.vsc(v.horizon(city, (5.0, 0.1), 0.0, own_ref="OWN"))
    low, high = run(3), run(8)
    assert high < low < 39.6


# 5 ------------------------------------------------------------------------------------------------------------------
@pytest.mark.skipif(not EPW.exists(), reason="TMYx weather file not on this PC (git-ignored)")
def test_south_facade_gets_more_winter_sun_than_north():
    sun = v.load_sun(EPW)
    open_sky = np.zeros(181)
    south_geo, south_wmo = v.sun_hours(open_sky, 180.0, sun)
    north_geo, north_wmo = v.sun_hours(open_sky, 0.0, sun)
    assert south_wmo > north_wmo and south_geo > north_geo
    assert south_geo >= south_wmo                                # WMO hours are a subset of geometric hours


# 6 ------------------------------------------------------------------------------------------------------------------
def test_party_wall_edge_is_rejected():
    neighbour = ("NEXT", 5, box(0, 0.2, 10, 15))                 # another building right against the edge
    f = v.facade(v.City([own_block(), neighbour]), (0, 0, 10, 0), "OWN")
    assert not f["ok"] and f["reason"] == "party_wall"


# 7 ------------------------------------------------------------------------------------------------------------------
def test_no_open_space_in_front_is_rejected_and_open_street_is_kept():
    shed = ("SHED", 1, box(-5, 1.2, 15, 8))                      # 1.1 m in front (< 1.5 m ray): no street here
    f = v.facade(v.City([own_block(), shed]), (0, 0, 10, 0), "OWN")
    assert not f["ok"] and f["reason"] == "no_open_space"
    street = ("OPP", 5, box(-50, 12, 60, 30))                    # 12 m street: a real facade, facing north
    f = v.facade(v.City([own_block(), street]), (10, 0, 0, 0), "OWN")
    assert f["ok"] and f["bearing"] == pytest.approx(0.0, abs=0.5)
    assert f["point"] == pytest.approx((5.0, 0.1), abs=1e-6)
    # facade line drawn 2 m in front of the footprint (map and Catastro disagree): still faces the street, and the
    # observer moves back to 0.1 m outside the own footprint
    f = v.facade(v.City([own_block(), ("OPP", 5, box(-50, 14, 60, 30))]), (10, 2, 0, 2), "OWN")
    assert f["ok"] and f["bearing"] == pytest.approx(0.0, abs=0.5)
    assert f["normal_guess"] and f["moved"] and f["point"] == pytest.approx((5.0, 0.1), abs=1e-6)
    # a 1.6 m lane is a real street with the 1.5 m open-space ray
    f = v.facade(v.City([own_block(), ("LANE", 4, box(-50, 1.7, 60, 15))]), (10, 0, 0, 0), "OWN")
    assert f["ok"]
