"""Panel-mount 5.5 x 2.1 mm DC barrel jack with leads (CU-PLG), an approximation.

The parts list's jack (Amazon B08SJM2G52) comes with red and black leads, a
knurled front flange, a hex nut, and a rubber cap with a gasket ring. It goes
through the wall from outside: the flange rests on the wall's outer face and
the nut, a separate part (barrel-jack-nut.py), holds it from inside. The cap and gasket are left out, as in the built
box (docs/media/pumps-unit/pumps-unit-complete-front.jpg).

Frame: origin at the centre of the wall's hole, on the wall's inner face.
+Y points out through the wall, which is `wall` mm thick.

Where the values come from:
- Thread 10.9 mm: the 11 mm holes of the control box and the pumps box,
  measured from their STEP files.
- Socket for the plug's 5.5 mm sleeve, centre pin for its 2.1 mm bore: the
  product's listing.
- Flange 12.5 mm across and socket 6.4 mm: scaled from the
  listing's photo against the 11 mm hole (the photo has no other scale).
- Thread pitch 0.75 mm (a common fine pitch at this size; the listing gives
  none), thicknesses, the rear body and the leads' length: guessed.
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

wall = 4.0

thread_d = 10.9
pitch = 0.75
thread_depth = 0.45
ridge_root = 0.6 * pitch
ridge_crest = 0.15 * pitch
flange_d = 12.5
flange_t = 2.5
knurls = 40
socket_d = 6.4
socket_depth = 10.0  # takes a standard 9.5 to 10 mm plug sleeve
pin_d = 2.0
thread_inside = 4.0  # thread length behind the wall's inner face
body_d = 9.0  # rear body under its heat-shrink
body_depth = 10.0
lead_d = 1.6
lead_length = 10.0  # stubs only: the box's wiring is not modelled


def rod(diameter, y0, y1):
    """A cylinder along Y from y0 to y1."""
    return cq.Workplane("XZ").circle(diameter / 2).extrude(-(y1 - y0)).translate((0, y0, 0))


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


front = wall + flange_t

# Threaded barrel through the wall: its core, and the thread's ridge.
r_core = thread_d / 2 - thread_depth
part = rod(2 * r_core, -thread_inside, wall)
part = part.union(helical_ridge(r_core, thread_d / 2, -thread_inside - pitch, wall + pitch, -thread_inside, wall))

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

# Rear body, then the two leads.
back = -thread_inside - body_depth
part = part.union(rod(body_d, back, -thread_inside))
for x in (-1.3, 1.3):
    part = part.union(rod(lead_d, back - lead_length, back + 0.1).translate((x, 0, 0)))

show_object(part)
