"""Zip tie holding a circulation pump to the pumps box's front wall.

An approximation from the photos docs/media/pumps-unit/pumps-unit-lid-open.jpg
and pumps-unit-box-assembled.jpg: the tie goes round the motor just behind the
pump body and out through the front wall's two holes, its head and a trimmed
tail on the upper inside. The build guide's text calls for the manufacturer's
hardware and two 16 mm M3 screws instead, which no photo shows.

Where the values come from:
- Motor radius and place of the holes (3.24 mm across): measured on the models.
- Strap, head and tail sizes: guessed, a common 2.5 mm tie.

The pump sits 2.9 mm off the wall at the motor, so the strap bridges that gap.

Frame: pump axis along X at the origin, Z up, front wall toward -Y.
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

motor_r = 12.1
wall_inner = -15.0
wall_outer = -19.0
hole_top = 15.0
hole_bottom = -18.0
strap_width = 2.5
strap_thickness = 1.0
clearance = 0.05
head_angle = 50.0
head_size = 4.6
head_height = 3.4
tail_length = 9.0

r = motor_r + clearance + strap_thickness / 2
y_out = wall_outer - clearance - strap_thickness / 2


def tangent_angle(z, side):
    """Angle at which a line from the hole's inner end touches the strap's circle."""
    return math.atan2(z, wall_inner) % (2 * math.pi) - side * math.acos(r / math.hypot(wall_inner, z))


def on_circle(angle):
    return (r * math.cos(angle), r * math.sin(angle))


top = tangent_angle(hole_top, 1)
bottom = tangent_angle(hole_bottom, -1)

def outline(offset):
    """The strap's centre line, offset: outside the wall, through both holes, round the motor."""
    return (
        cq.Workplane("YZ")
        .moveTo(y_out, hole_bottom).lineTo(y_out, hole_top).lineTo(wall_inner, hole_top).lineTo(*on_circle(top))
        .threePointArc((r, 0), on_circle(bottom)).lineTo(wall_inner, hole_bottom).close()
        .offset2D(offset)
    )


half = strap_thickness / 2
strap = outline(half).extrude(strap_width / 2, both=True).cut(outline(-half).extrude(strap_width, both=True))

# Head and tail, standing off the strap.
base = motor_r + clearance
head = cq.Workplane("XY").box(head_size, head_size, head_height, centered=(True, True, False)).translate((0, 0, base + 0.3))
tail = cq.Workplane("XY").box(strap_width, strap_thickness, tail_length, centered=(True, True, False)).translate((0, 0, base + head_height))
strap = strap.union(head.union(tail).rotate((0, 0, 0), (1, 0, 0), head_angle - 90))

show_object(strap)
