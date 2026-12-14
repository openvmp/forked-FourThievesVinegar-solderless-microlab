"""Cable plug of the pluggable terminal block (SP-PC12, SP-PC8), an approximation.

The MicroLab cables end in these plugs (docs/media/control-unit/cable-ends.jpg,
cable-parts.jpg). Their front has a nose for each terminal that goes into the
panel connector's pockets, around its contact pin. At each end a flange holds a
captive screw that goes into the connector's threaded insert. The wires go in
at the back, each with an orange push button above it to open its spring
clamp.

Frame: origin at the panel connector's face (panel-terminal-block.py), at its
window's centre. +Y points away from the box, so the plug lies at y > 0 and its
noses and screws reach into the connector at y < 0.

Where the values come from:
- Pitch, pockets, contact pins and inserts: panel-terminal-block.py, which
  this plug must fit (passed in as parameters where they vary).
- Body depth and height, flanges, screws, wire entries and buttons: scaled from
  the photos against the pitch, guessed.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

pins = 8
pitch = 3.81
window_width = 41.5  # of the panel connector: decides whether it has inserts

depth = 15.0
z_bottom = -6.0
z_top = 7.0
nose_width = 2.8  # the connector's pockets are 3.0 x 4.4 x 6.0
nose_height = 4.2
nose_depth = 5.8
pin_hole = 1.3  # around the connector's 0.9 mm contact pin
insert_offset = 3.5  # as panel-terminal-block.py
insert_diameter = 2.5
screw_diameter = 2.3  # M2.5 shank, kept clear of the insert's bore
screw_reach = 5.0
head_diameter = 4.5
head_height = 1.8
flange_depth = 11.0
wire_z = -2.2
wire_hole = 2.3  # 18 AWG wire, 2.0 mm over its insulation
wire_hole_depth = 8.0
button_z = 3.0


def block(x0, x1, y0, y1, z0, z1):
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


def along_y(diameter, x, z, y0, y1):
    """A cylinder along Y from y0 to y1."""
    return cq.Workplane("XZ").circle(diameter / 2).extrude(-(y1 - y0)).translate((x, y0, z))


xs = [(i - (pins - 1) / 2) * pitch for i in range(pins)]
half = pins * pitch / 2 + 0.5

# Body, with a nose for each terminal at the front.
plug = block(-half, half, 0.0, depth, z_bottom, z_top)
for x in xs:
    nose = block(x - nose_width / 2, x + nose_width / 2, -nose_depth, 0.1, -nose_height / 2, nose_height / 2)
    nose = nose.cut(block(x - pin_hole / 2, x + pin_hole / 2, -nose_depth - 0.1, -0.5, -pin_hole / 2, pin_hole / 2))
    plug = plug.union(nose)

# Wire entry at the back, the push button above it, and a test hole on top.
for x in xs:
    plug = plug.cut(along_y(wire_hole, x, wire_z, depth - wire_hole_depth, depth + 0.1))
    plug = plug.union(block(x - 1.2, x + 1.2, depth - 0.1, depth + 0.4, button_z - 1.0, button_z + 1.0))
    plug = plug.cut(block(x - 0.6, x + 0.6, 6.0, 7.2, z_top - 2.0, z_top + 0.1))

# Flanges with captive screws, where the panel connector has its inserts.
insert_x = xs[-1] + insert_offset
if insert_x + insert_diameter / 2 + 0.5 <= window_width / 2 - 0.1:
    for sx in (-1, 1):
        x = sx * insert_x
        outer = x + sx * (head_diameter / 2 + 0.6)
        plug = plug.union(block(min(x, outer, sx * half), max(x, outer, sx * half), 0.0, flange_depth, z_bottom, z_top))
        plug = plug.cut(along_y(head_diameter + 0.4, x, 0.0, flange_depth - head_height - 0.5, flange_depth + 0.1))
        screw = along_y(screw_diameter, x, 0.0, -screw_reach, flange_depth - head_height - 0.5)
        head = along_y(head_diameter, x, 0.0, flange_depth - head_height - 0.5, flange_depth - 0.5)
        head = head.cut(block(x - head_diameter / 2, x + head_diameter / 2, flange_depth - 1.2, flange_depth, -0.3, 0.3))
        plug = plug.union(screw).union(head)

show_object(plug)
