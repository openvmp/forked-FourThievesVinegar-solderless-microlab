"""Syringe support (RU-SUP): a wire coat hanger bent into a loop, with the
straps that hold the syringes to it; an approximation.

The build guide: cut the hanger so it reaches about 3 inches beyond the pumps
box on either side, bend two 90 degree bends at each end, insert the ends into
the holes in the box's top corners, and strap the syringes to it
(docs/assembly-reactor-unit.md, photo docs/media/pumps-unit/syringe-supports.jpeg).

Where the values come from:
- The ends go into the 3 mm holes at the top corners of the box's front face
  (box frame x 5 and 183, z 183), insert_depth into them (guessed).
- Out of the holes the wire comes forward to standoff, so that the bar runs
  just behind the syringe barrels, then up to bar_height and across: in the
  photo the bar is about 55 mm above the holes, level with the straps.
- Wire 2.2 mm across, bends 4 mm in radius: typical of a wire hanger, guessed.
- The syringes rest 0.1 mm off the wire: pump-x's against the left leg, the
  others against the bar. Their barrels' axes (barrels) are measured from a
  microlab export; if the pumps or syringes move, measure them again.
- Straps: the black hook-and-loop bands of the photo, strap_width wide and
  strap_thickness thick (guessed), one round each barrel and the wire where
  they cross. A strap lies across the bisector of the barrel and the wire, the
  way a band round two crossing rods settles; across its width each section
  is the outline round the barrel's and the wire's cuts, strap_gap off them.

Frame: the pumps box's frame (origin at its lower left front corner, +Y into
the box, +Z up).
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

wire_d = 2.2
bend_radius = 4.0
hole_x = (5.0, 183.0)
hole_z = 183.0
insert_depth = 20.0
standoff = -11.0
bar_height = 239.0

# A point on each barrel's axis and its direction, toward the plunger.
barrels = [
    ((8.835, -23.0, 217.848), (-0.617, 0.0, 0.7869)),
    ((71.335, -23.0, 217.848), (-0.617, 0.0, 0.7869)),
    ((133.835, -23.0, 217.848), (-0.617, 0.0, 0.7869)),
]
barrel_d = 21.55
strap_width = 16.0
strap_thickness = 1.5
strap_gap = 0.2
strap_sections = 9
strap_points = 72


def bent_path(points, radius):
    """Lines through the points, each corner rounded with an arc of the radius."""
    edges, current = [], points[0]
    for before, corner, after in zip(points, points[1:], points[2:]):
        a = (corner - before).normalized()
        b = (after - corner).normalized()
        start, end = corner - a * radius, corner + b * radius
        centre = corner - a * radius + b * radius
        middle = centre + (a - b) * (radius / math.sqrt(2))
        edges.append(cq.Edge.makeLine(current, start))
        edges.append(cq.Edge.makeThreePointArc(start, middle, end))
        current = end
    edges.append(cq.Edge.makeLine(current, points[-1]))
    return cq.Wire.assembleEdges(edges)


points = [
    cq.Vector(hole_x[0], insert_depth, hole_z),
    cq.Vector(hole_x[0], standoff, hole_z),
    cq.Vector(hole_x[0], standoff, bar_height),
    cq.Vector(hole_x[1], standoff, bar_height),
    cq.Vector(hole_x[1], standoff, hole_z),
    cq.Vector(hole_x[1], insert_depth, hole_z),
]
path = bent_path(points, bend_radius)
start_plane = cq.Plane(origin=points[0], xDir=(1, 0, 0), normal=(points[1] - points[0]).normalized())
result = cq.Workplane(start_plane).circle(wire_d / 2).sweep(cq.Workplane(obj=path), transition="round")


def closest(p, a, q, w):
    """Parameters (s, t) of the closest points of lines p + a s and q + w t."""
    r = p - q
    aa, ww, aw, ar, wr = a.dot(a), w.dot(w), a.dot(w), a.dot(r), w.dot(r)
    den = aa * ww - aw * aw
    return (aw * wr - ww * ar) / den, (aa * wr - aw * ar) / den


def hull(points):
    """Convex hull of 2D points, counter-clockwise (monotone chain)."""
    pts = sorted(set(points))

    def half(seq):
        out = []
        for pt in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (pt[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (pt[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(pt)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def resample(polygon, centre, n):
    """n points on a convex polygon, along rays from centre at even angles."""
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n
        d = (math.cos(th), math.sin(th))
        best = None
        for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
            ex, ey = x1 - x0, y1 - y0
            den = d[0] * ey - d[1] * ex
            if abs(den) < 1e-12:
                continue
            k = ((x0 - centre[0]) * ey - (y0 - centre[1]) * ex) / den
            m = ((x0 - centre[0]) * d[1] - (y0 - centre[1]) * d[0]) / den
            if k > 0 and -1e-9 <= m <= 1 + 1e-9 and (best is None or k < best):
                best = k
        out.append((centre[0] + d[0] * best, centre[1] + d[1] * best))
    return out


def strap(axis_point, axis_dir):
    """The strap round a barrel and the straight piece of wire it rests on."""
    p, a = cq.Vector(*axis_point), cq.Vector(*axis_dir).normalized()
    best = None
    for q0, q1 in zip(points, points[1:]):
        w = (q1 - q0).normalized()
        s, t = closest(p, a, q0, w)
        cw = q0 + w * t
        inside = bend_radius <= t <= (q1 - q0).Length - bend_radius
        gap = (cw - (p + a * s)).Length
        if inside and (best is None or gap < best[0]):
            best = (gap, p + a * s, cw, w if w.dot(a) >= 0 else w * -1)
    _, ca, cw, w = best
    n = (a + w).normalized()
    u = (cw - ca).normalized()
    v = n.cross(u)
    cos_a = a.dot(n)
    middle = (ca + cw) * 0.5
    rb, rw = barrel_d / 2, wire_d / 2

    def section(offset, extra):
        origin = middle + n * offset
        found, centres = [], []
        for centre_on_line, direction, radius in ((ca, a, rb), (cw, w, rw)):
            k = (origin - centre_on_line).dot(n) / direction.dot(n)
            c = centre_on_line + direction * k - origin
            cu, cv = c.dot(u), c.dot(v)
            centres.append((cu, cv))
            r = radius + strap_gap + extra
            found += [(cu + r * math.cos(2 * math.pi * i / strap_points), cv + r / cos_a * math.sin(2 * math.pi * i / strap_points)) for i in range(strap_points)]
        mid = ((centres[0][0] + centres[1][0]) / 2, (centres[0][1] + centres[1][1]) / 2)
        ring = resample(hull(found), mid, strap_points)
        pts3 = [origin + u * x + v * y for x, y in ring]
        return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts3, periodic=True)])

    offsets = [strap_width * (i / (strap_sections - 1) - 0.5) for i in range(strap_sections)]
    outer = cq.Solid.makeLoft([section(o, strap_thickness) for o in offsets])
    inner = cq.Solid.makeLoft([section(o, 0.0) for o in offsets])
    return outer.cut(inner)


show_object(result, name="wire")
for i, (axis_point, axis_dir) in enumerate(barrels):
    show_object(strap(axis_point, axis_dir), name="strap-%d" % (i + 1))
