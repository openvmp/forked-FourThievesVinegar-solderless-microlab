"""Silicone tube or cable along a route (TC-ST7 7 x 5 mm, SP-STB 8 x 5 mm, RU-TMP cable).

APPROXIMATION: the tubes are flexible and cut by hand, so they have no fixed
shape. Each route is drawn for the layout in microlab.assy, in that assembly's
frame, and has to be redrawn when a unit moves.

- points: "x,y,z; x,y,z; ..." in mm. The first and the last segment are
  straight (a tube pushed on a nozzle or hanging in a jar); a spline through
  the points in between joins them.
- start_fit, end_fit: the fitting the tube is pushed onto at that end, as
  "s,r; s,r; ..." pairs: the fitting's radius r at s mm from the tube's end,
  inwards. Empty for none. Over the fitting the bore follows r (never
  narrower than the tube's own) and the wall thins so that its cross-section
  keeps its area, as stretched silicone does; past it the bore tapers back
  over taper mm.
- tube_id 0 gives a solid cable.
"""

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

tube_od = 7.0
tube_id = 5.0
points = "0,0,0; 0,0,20; 30,0,60; 60,0,20; 60,0,0"
start_fit = ""
end_fit = ""
taper = 3.0

route = [cq.Vector(*[float(v) for v in p.split(",")]) for p in points.split(";") if p.strip()]


def sweep(edge, outer, inner):
    p = edge.startPoint()
    t = edge.tangentAt(0)
    side = cq.Vector(0, 0, 1) if abs(t.z) < 0.9 else cq.Vector(1, 0, 0)
    plane = cq.Plane(origin=p, xDir=t.cross(side).normalized(), normal=t)
    profile = cq.Workplane(plane).circle(outer / 2)
    if inner > 0:
        profile = profile.circle(inner / 2)
    solid = profile.sweep(cq.Workplane(obj=cq.Wire.assembleEdges([edge]))).val()
    # OCC can return an empty solid for some splines (seen with three collinear
    # points in a row); fail rather than build a tube with a piece missing.
    if solid.Volume() < 1.0:
        raise ValueError("the sweep along the route came out empty; move its points")
    return solid


def fit_profile(fit):
    """[(s, bore radius, outer radius)] from the tube's end inwards, or []."""
    pairs = [[float(v) for v in p.split(",")] for p in fit.split(";") if p.strip()]
    if not pairs:
        return []
    r0, area = tube_id / 2, (tube_od / 2) ** 2 - (tube_id / 2) ** 2
    rows = [(s, max(r0, r)) for s, r in pairs]
    s_end, r_end = rows[-1]
    for i in range(1, 9):  # smoothstep back to the tube's own bore
        k = i / 8
        rows.append((s_end + taper * k, r_end + (r0 - r_end) * (3 * k * k - 2 * k * k * k)))
    return [(s, r, (r * r + area) ** 0.5) for s, r in rows]


def fitted_end(end, inward, profile):
    """The tube's end over a fitting: the profile revolved about the tube's axis."""
    outline = [(r, s) for s, r, _ in profile] + [(ro, s) for s, _, ro in reversed(profile)]
    solid = cq.Workplane("XZ").polyline(outline).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()
    side = cq.Vector(0, 0, 1) if abs(inward.z) < 0.9 else cq.Vector(1, 0, 0)
    plane = cq.Plane(origin=end, xDir=inward.cross(side).normalized(), normal=inward)
    return solid.transformShape(plane.rG)


def straight(end, other, fit):
    """A straight end of the tube, from its end to the next route point."""
    inward = (other - end).normalized()
    profile = fit_profile(fit)
    pieces = []
    plain_from = end
    if profile:
        length = profile[-1][0]
        if length >= (other - end).Length:
            raise ValueError("the fitting is longer than the tube's straight end")
        pieces.append(fitted_end(end, inward, profile))
        plain_from = end + inward * length
    pieces.append(sweep(cq.Edge.makeLine(plain_from, other), tube_od, tube_id))
    return pieces


start_dir = (route[1] - route[0]).normalized()
end_dir = (route[-1] - route[-2]).normalized()

pieces = straight(route[0], route[1], start_fit)
pieces += straight(route[-1], route[-2], end_fit)
if len(route) > 3:
    spline = cq.Edge.makeSpline(route[1:-1], tangents=[start_dir, end_dir], scale=False)
    pieces.append(sweep(spline, tube_od, tube_id))

tube = cq.Workplane("XY")
for piece in pieces:
    tube = tube.union(piece)

show_object(tube)
