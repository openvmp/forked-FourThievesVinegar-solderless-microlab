"""Hex nut of the panel-mount DC barrel jack (CU-PLG), an approximation.

It comes with the jack (barrel-jack-panel.py) and holds it to the wall from
inside. Built in the jack's frame: +Y points out through the wall, and the nut
lies on the wall's inner face (y = 0), behind it.

Thread as the jack's (10.9 mm, pitch 0.75 mm guessed), with 0.05 mm
clearance at the crests and 0.1 mm at the roots; 14 mm across flats, scaled
from the listing's photo; thickness guessed.
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

thread_d = 10.9
pitch = 0.75
thread_depth = 0.45
ridge_root = 0.6 * pitch
ridge_crest = 0.15 * pitch
thread_inside = 4.0  # where the jack's thread starts, as in barrel-jack-panel.py
nut_af = 14.0
nut_t = 2.5


def helical_ridge(r_in, r_out, y_start, y_end, y0, y1):
    """A thread ridge along Y, cut to y0..y1: a trapezoid, `ridge_root` wide at
    r_in (the surface it stands on) and `ridge_crest` at r_out, swept on a
    right-hand helix that starts at y_start. The jack's and the nut's helices
    start half a pitch apart, so they mesh: keep that when changing either.
    The flanks run on 0.3 mm into the body, with no edge on its surface: OCC
    fails to fuse a helical edge that lies on a cylinder."""
    path = cq.Wire.makeHelix(pitch, y_end - y_start, r_in)
    embed = 0.3
    r_root = r_in + (embed if r_in > r_out else -embed)
    w_root = ridge_root + (ridge_root - ridge_crest) * embed / abs(r_out - r_in)
    profile = (
        cq.Workplane("XZ")
        .polyline([(r_root, -w_root / 2), (r_out, -ridge_crest / 2), (r_out, ridge_crest / 2), (r_root, w_root / 2)])
        .close()
    )
    ridge = profile.sweep(cq.Workplane().add(path), isFrenet=True)
    ridge = ridge.translate((0, 0, y_start)).rotate((0, 0, 0), (1, 0, 0), -90)
    slab = cq.Workplane("XZ").circle(r_out + 1).extrude(-(y1 - y0)).translate((0, y0, 0))
    return ridge.intersect(slab)

# Hex with chamfered outer edges, then the bore and its thread. The bore's
# edges stay sharp: with them chamfered, OCC drops the thread from the union.
r_bore = thread_d / 2 + 0.05
nut = (
    cq.Workplane("XZ")
    .polygon(6, nut_af / math.cos(math.pi / 6))
    .extrude(nut_t)
    .edges("not |Y").chamfer(0.3)
    .cut(cq.Workplane("XZ").circle(r_bore).extrude(nut_t + 0.2).translate((0, 0.1, 0)))
)
r_tip = thread_d / 2 - thread_depth + 0.1
nut = nut.union(helical_ridge(r_bore, r_tip, -thread_inside - pitch / 2, pitch, -nut_t + 0.05, -0.05))

show_object(nut)
