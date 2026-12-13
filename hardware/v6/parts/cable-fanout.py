"""Wires of a MicroLab cable between its plug and its wire wrap, an approximation.

The 8- and 12-pin cables are two and three lengths of flat 4-wire 18 gauge
cable (SP-CAB) in a split wire wrap (SP-SWW) that stops short of the plugs
(docs/media/control-unit/cable-ends.jpg, cables-assembled.jpg). Out of the
wrap, each flat cable runs on as a bonded strip to its four neighbouring
terminals, and splits into single wires only just before the plug, where they
spread to the terminals' pitch.

Frame: the plug's (panel-terminal-plug.py): origin at the panel connector's
face, +Y away from the box. Each wire starts in its wire entry at the plug's
back; the strips end at y = `tail`, where the wrap starts (the cable part).
There they lie stacked flat, centred on (0, wire_z).

Each strip first moves up or down to its row in the stack and then sideways,
on the same smooth step, so strips never cross. It stays flat: the sweep is
steered by a copy of its path 10 mm above it. A Frenet sweep turns the strip on
edge where the path's curvature changes direction, and a sweep with a fixed
normal collapses it.

Where the values come from:
- Pitch, wire height and plug depth: panel-terminal-plug.py.
- Wire 2.0 mm over its insulation and bonded at a 2.0 mm pitch: typical for
  flat 18 AWG cable. Split length and fan-out length: scaled from the photos,
  guessed.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

pins = 8
pitch = 3.81
plug_depth = 15.0
wire_z = -2.2
wire_d = 2.0
strip_pitch = 2.0  # between the bonded wires of a flat cable
web = 1.2  # thickness of the strip between its wires
inserted = 6.0  # wire length inside the plug's wire entry
split = 15.0  # single wires between the plug's back and the strip
tail = 55.0  # from the connector's face to the wrap
row_spacing = 2.1  # between the stacked strips in the wrap
z_end = 0.3  # share of the strip over which the rows separate

strips = pins // 4
xs = [(i - (pins - 1) / 2) * pitch for i in range(pins)]
y_out = plug_depth + 2.0  # where the wires leave the plug's back
y_split = y_out + split
Y = cq.Vector(0, 1, 0)


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def spline(points):
    return cq.Edge.makeSpline(points, tangents=[Y, Y])


def strip_section():
    """Profile of a flat cable in the XY plane, centred on the origin: four
    wires, each bulging above and below the web that joins them."""
    r, h = wire_d / 2, web / 2
    w = (r * r - h * h) ** 0.5  # half the width of a bulge where it meets the web
    c = [(k - 1.5) * strip_pitch for k in range(4)]
    wp = cq.Workplane("XY").moveTo(c[0] + w, -h).threePointArc((c[0] - r, 0), (c[0] + w, h))
    for x in c[1:3]:
        wp = wp.lineTo(x - w, h).threePointArc((x, r), (x + w, h))
    wp = wp.lineTo(c[3] - w, h).threePointArc((c[3] + r, 0), (c[3] - w, -h))
    for x in reversed(c[1:3]):
        wp = wp.lineTo(x + w, -h).threePointArc((x, -r), (x - w, -h))
    return wp.close().val()


section = strip_section()
steps = [j / 13 for j in range(14)]
solids = []
for s in range(strips):
    cx = sum(xs[4 * s: 4 * s + 4]) / 4  # the strip's centre at the split
    bz = wire_z + ((strips - 1) / 2 - s) * row_spacing  # its row in the wrap

    # Single wires: straight out of their entries, then together onto the strip.
    for k in range(4):
        x = xs[4 * s + k]
        sx = cx + (k - 1.5) * strip_pitch
        p0 = cq.Vector(x, plug_depth - inserted, wire_z)
        fan = [cq.Vector(x + (sx - x) * smooth(t), y_out + t * split, wire_z) for t in steps]
        path = cq.Wire.assembleEdges([cq.Edge.makeLine(p0, fan[0]), spline(fan)])
        circle = cq.Wire.makeCircle(wire_d / 2, p0, Y)
        solids.append(cq.Solid.sweep(circle, [], path, True, False, None, "right"))

    # The strip: to its row first, then sideways onto the wrap's axis.
    track = [
        cq.Vector(
            cx * (1 - smooth((t - z_end) / (1 - z_end))),
            y_split + t * (tail - y_split),
            wire_z + (bz - wire_z) * smooth(t / z_end),
        )
        for t in steps
    ]
    # The section, turned from XY into XZ and moved to the strip's start.
    profile = section.rotate(cq.Vector(), cq.Vector(1, 0, 0), 90).translate(cq.Vector(cx, y_split, wire_z))
    path = cq.Wire.assembleEdges([spline(track)])
    above = cq.Wire.assembleEdges([spline([p + cq.Vector(0, 0, 10) for p in track])])
    solids.append(cq.Solid.sweep(profile, [], path, True, False, above))

show_object(cq.Workplane().add(cq.Compound.makeCompound(solids)))
