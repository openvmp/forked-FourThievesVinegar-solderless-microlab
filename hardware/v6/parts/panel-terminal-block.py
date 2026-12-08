"""Panel-mount pluggable terminal block (SP-PC12, SP-PC8, SP-PC2), an approximation.

The docs' connector has three pieces (docs/media/control-unit/
connector_parts.png): a mount plate screwed to the outside of the case, a
header with screw terminals clipped into it from inside, and a plug for the
cable outside. The plug belongs to the cable and is left out.

- Outside (connector_front.png, 8pin_socket_front.png): the header's face shows
  through the plate, with a pocket and a contact pin for each terminal and a
  brass threaded insert at each end for the plug's screws.
- Inside (8pin_socket_back.jpeg): a slotted screw on top and a square wire entry
  at the back for each terminal, with a small test hole between them.

Frame: origin at the centre of the wall's window, on the wall's inner face.
+Y points out through the wall, which is `wall` mm thick.

Where the values come from:
- Window, screw hole spacing and hole height (above the window's bottom
  edge): the boxes' cut-outs, measured from their STEP files (passed in as
  parameters).
- Pitch 3.81 mm: the 8- and 12-pin cut-outs both fit n x 3.81 mm plus a fixed
  margin, which points to 3.81 mm pluggable blocks.
- Pockets, pins, inserts, screws, wire entries, plate thickness and depth:
  scaled from the photos against the pitch, guessed.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

pins = 8
pitch = 3.81
window_width = 41.5
window_height = 12.5
hole_spacing = 47.0
hole_height = 4.85
wall = 4.0

plate_thickness = 2.5
socket_depth = 14.0
clearance = 0.1
hole_diameter = 3.4

pocket_width = 3.0
pocket_height = 4.4
pocket_depth = 6.0
contact = 0.9  # square contact pin
insert_diameter = 2.5
insert_offset = 3.5  # from the outer pin to the insert's axis
screw_diameter = 3.0
screw_from_back = 3.5
entry = 3.0  # square wire entry
entry_depth = 7.0


def block(x0, x1, y0, y1, z0, z1):
    return (
        cq.Workplane("XY")
        .box(x1 - x0, y1 - y0, z1 - z0, centered=False)
        .translate((x0, y0, z0))
    )


def along_y(diameter, x, z, y0, y1):
    """A cylinder along Y from y0 to y1."""
    return cq.Workplane("XZ").circle(diameter / 2).extrude(-(y1 - y0)).translate((x, y0, z))


def along_z(diameter, x, y, z0, z1):
    """A cylinder along Z from z0 to z1."""
    return cq.Workplane("XY").circle(diameter / 2).extrude(z1 - z0).translate((x, y, z0))


hole_dz = hole_height - window_height / 2
half_w = window_width / 2 - clearance
half_h = window_height / 2 - clearance
face = wall + plate_thickness  # the header's face, flush with the plate's
xs = [(i - (pins - 1) / 2) * pitch for i in range(pins)]

# Header face filling the window and the plate's opening.
part = block(-half_w, half_w, 0.0, face, -half_h, half_h)

# Mount plate on the outside, covering the window and the screw holes.
plate_x = hole_spacing / 2 + 3.5
plate_z0 = min(-window_height / 2 - 1.0, hole_dz - 3.5)
plate_z1 = max(window_height / 2 + 1.0, hole_dz + 3.5)
plate = block(-plate_x, plate_x, wall, face, plate_z0, plate_z1)
for x in (-hole_spacing / 2, hole_spacing / 2):
    plate = plate.cut(along_y(hole_diameter, x, hole_dz, wall - 0.1, face + 0.1))
part = part.union(plate)

# A pocket with its contact pin for each terminal.
for x in xs:
    part = part.cut(block(x - pocket_width / 2, x + pocket_width / 2, face - pocket_depth, face + 0.1,
                          -pocket_height / 2, pocket_height / 2))
    part = part.union(block(x - contact / 2, x + contact / 2, face - pocket_depth - 0.1, face - 1.0,
                            -contact / 2, contact / 2))

# Threaded inserts for the plug's screws, where the window leaves room.
insert_x = xs[-1] + insert_offset
if insert_x + insert_diameter / 2 + 0.5 <= half_w:
    for x in (-insert_x, insert_x):
        part = part.cut(along_y(insert_diameter, x, 0.0, face - 6.0, face + 0.1))

# Terminal body inside the case.
body_x = min(pins * pitch / 2 + 1.0, half_w)
body = block(-body_x, body_x, -socket_depth, 0.0, -half_h, half_h)
screw_y = -socket_depth + screw_from_back
screw_bottom = half_h - 3.0
entry_z0 = -half_h + 0.8
for x in xs:
    # Screw in its recess on top, its slot across the row.
    body = body.cut(along_z(screw_diameter, x, screw_y, screw_bottom, half_h + 0.1))
    head = along_z(screw_diameter - 0.3, x, screw_y, screw_bottom, half_h - 1.2)
    head = head.cut(block(x - screw_diameter / 2, x + screw_diameter / 2, screw_y - 0.3, screw_y + 0.3,
                          half_h - 1.8, half_h - 1.1))
    body = body.union(head)
    # Wire entry at the back, and the test hole above it.
    body = body.cut(block(x - entry / 2, x + entry / 2, -socket_depth - 0.1, -socket_depth + entry_depth,
                          entry_z0, entry_z0 + entry))
    test_z = (entry_z0 + entry + screw_bottom) / 2
    body = body.cut(block(x - 0.8, x + 0.8, -socket_depth - 0.1, -socket_depth + 1.5, test_z - 0.5, test_z + 0.5))
part = part.union(body)

show_object(part)
