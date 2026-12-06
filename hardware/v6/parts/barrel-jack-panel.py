"""Panel-mount 5.5 x 2.1 mm DC barrel jack with leads (CU-PLG), an approximation.

The parts list's jack (Amazon B08SJM2G52) comes with red and black leads, a
knurled front flange, a hex nut, and a rubber cap with a gasket ring. It goes
through the wall from outside: the flange rests on the wall's outer face and
the nut holds it from inside. The cap and gasket are left out, as in the built
box (docs/media/pumps-unit/pumps-unit-complete-front.jpg).

Frame: origin at the centre of the wall's hole, on the wall's inner face.
+Y points out through the wall, which is `wall` mm thick.

Where the values come from:
- Thread 10.9 mm: the 11 mm holes of the control box and the pumps box,
  measured from their STEP files.
- Socket for the plug's 5.5 mm sleeve, centre pin for its 2.1 mm bore: the
  product's listing.
- Flange 12.5 mm across, socket 6.4 mm, nut 14 mm across flats: scaled from the
  listing's photo against the 11 mm hole (the photo has no other scale).
- Thicknesses, the rear body and the leads' length: guessed.
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

wall = 4.0

thread_d = 10.9
flange_d = 12.5
flange_t = 2.5
knurls = 40
socket_d = 6.4
socket_depth = 9.0
pin_d = 2.0
nut_af = 14.0
nut_t = 2.5
thread_inside = 4.0  # thread length behind the wall's inner face
body_d = 9.0  # rear body under its heat-shrink
body_depth = 10.0
lead_d = 1.6
lead_length = 10.0  # stubs only: the box's wiring is not modelled


def rod(diameter, y0, y1):
    """A cylinder along Y from y0 to y1."""
    return cq.Workplane("XZ").circle(diameter / 2).extrude(-(y1 - y0)).translate((0, y0, 0))


front = wall + flange_t

# Threaded barrel through the wall.
part = rod(thread_d, -thread_inside, wall)

def knurl(i):
    """One groove of the flange's knurl."""
    a = 2 * math.pi * i / knurls
    return rod(0.5, wall - 0.1, front + 0.1).translate((flange_d / 2 * math.cos(a), 0, flange_d / 2 * math.sin(a)))


# Knurled front flange on the wall's outer face, its front edge chamfered.
flange = rod(flange_d, wall, front).faces(">Y").edges().chamfer(0.4)
for i in range(knurls):
    flange = flange.cut(knurl(i))
part = part.union(flange)

# Socket for the plug's sleeve, with the round-tipped centre pin standing in it.
part = part.cut(rod(socket_d, front - socket_depth, front + 0.1))
pin_tip = front - 2.0  # the rounded tip stays 2 mm inside the socket
part = part.union(rod(pin_d, front - socket_depth - 0.1, pin_tip - pin_d / 2))
part = part.union(cq.Workplane("XY").sphere(pin_d / 2).translate((0, pin_tip - pin_d / 2, 0)))

# Hex nut on the wall's inner face.
nut = (
    cq.Workplane("XZ")
    .polygon(6, nut_af / math.cos(math.pi / 6))
    .extrude(nut_t)
    .cut(rod(thread_d, -nut_t - 0.1, 0.1))
)
part = part.union(nut)

# Rear body, then the two leads.
back = -thread_inside - body_depth
part = part.union(rod(body_d, back, -thread_inside))
for x in (-1.3, 1.3):
    part = part.union(rod(lead_d, back - lead_length, back + 0.1).translate((x, 0, 0)))

show_object(part)
