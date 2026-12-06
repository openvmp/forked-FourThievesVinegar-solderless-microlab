"""Hex nut of the panel-mount DC barrel jack (CU-PLG), an approximation.

It comes with the jack (barrel-jack-panel.py) and holds it to the wall from
inside. Built in the jack's frame: +Y points out through the wall, and the nut
lies on the wall's inner face (y = 0), behind it.

Thread 10.9 mm as the jack's; 14 mm across flats, scaled from the listing's
photo; thickness guessed.
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

thread_d = 10.9
nut_af = 14.0
nut_t = 2.5

nut = (
    cq.Workplane("XZ")
    .polygon(6, nut_af / math.cos(math.pi / 6))
    .circle(thread_d / 2)
    .extrude(nut_t)
    .edges("not |Y").chamfer(0.3)
)

show_object(nut)
