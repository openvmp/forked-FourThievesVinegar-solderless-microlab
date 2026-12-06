"""Band for the reactor core's inner jar (part of RU-COR), an approximation.

The docs: "Place the jar lid ring over the manifold core", so the core's
66 mm disc (3 mm thick) takes the place of the lid's disc, clamped between
this band's flange and the jar's rim.

The band keeps the earlier model's sizes where it can: a 61 mm thread (a real
regular-mouth band is 70 mm), 3.5 mm pitch, 1 mm wall and flange, and a 52 mm
opening. Two changes make room for the disc:
- disc_clearance: the inside wall is at r 33.2, 0.2 mm clear of the disc.
- disc_space: the thread starts this far under the flange, below the disc.

Frame: flange at z 0 to 1, the wall and thread toward +Z.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

inner_diameter = 52.0
mason_thread_od = 61.0
thread_pitch = 3.5
thread_h = thread_pitch * 2.5
wall_thickness = 1
thread_contour_diam = 2.1

disc_radius = 33.0
disc_clearance = 0.2
disc_space = 5.1

thread_r = mason_thread_od / 2 + thread_contour_diam
wall_inner_r = disc_radius + disc_clearance
wall_outer_r = wall_inner_r + wall_thickness
lid_h = disc_space + thread_h + 2

helix_wire = cq.Wire.makeHelix(pitch=thread_pitch, height=thread_h, radius=thread_r)

# A circle swept along a helix, moved down from the flange by disc_space.
threads = (
    cq.Workplane("XZ")
    .center(thread_r, 0)
    .circle(thread_contour_diam / 2)
    .sweep(helix_wire, isFrenet=True)
    .translate((0, 0, disc_space))
)

wall = (
    cq.Workplane("XY")
    .circle(wall_outer_r)
    .circle(wall_inner_r)
    .extrude(lid_h)
)

flange = (
    cq.Workplane("XY")
    .circle(wall_outer_r)
    .circle(inner_diameter / 2)
    .extrude(wall_thickness)
)

# Flange down, so the reactor core (built from this band) has its jars below.
band = wall.union(flange).union(threads).rotate((0, 0, 0), (1, 0, 0), 180)

show_object(band)
