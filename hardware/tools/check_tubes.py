"""Check the routed parts (tubes, thermistor cable): length, bends, gaps, overlaps.

The routes are the parameters of every part built by parts/silicone-tube.py,
read from hardware/v6/partcad.yaml after rendering its Jinja the way PartCAD
does, so variables in a route (the thermistor cable's ends) are filled in.
Edit them there and run this again. Needs a Python with CadQuery, jinja2 and
PyYAML.

    python hardware/tools/check_tubes.py
        Length, tightest bend and tube-to-tube gaps. Takes seconds: pairs whose
        sample boxes are 10 mm apart are skipped, the rest compared in numpy.

    python hardware/tools/check_tubes.py --step microlab.step --cache <dir>
        Also builds each tube with parts/silicone-tube.py and measures its
        exact overlap with every part its path comes near. The STEP is an
        export of the microlab assembly; --cache keeps one BREP per part so
        that later runs skip the slow STEP read.

    ... --move 1/2=0,50,0
        Shift the parts under a tree path first, to try a new unit position
        without exporting again.

    ... --only tube-heat-pump-to-coil
        Check some tubes only. An overlap with a peristaltic pump takes about
        8 minutes to measure, so run tubes in separate processes.

Parts placed directly in the exported assembly (tree paths like 1/5) are the
tubes of the previous export and are skipped; --skip adds more.
"""

import argparse
import itertools
import sys
import time
from pathlib import Path

import cadquery as cq
import jinja2
import numpy as np
import yaml
from cadquery import cqgi
from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepLProp import BRepLProp_CLProps
from OCP.BRepTools import BRepTools
from OCP.gp import gp_Trsf, gp_Vec
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS_Shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_overlaps  # noqa: E402

V6 = Path(__file__).resolve().parents[1] / "v6"
SCRIPT = V6 / "parts" / "silicone-tube.py"
MIN_VOLUME = check_overlaps.DEFAULT_MIN_VOLUME
GAP_LIMIT = 10.0  # report tube-to-tube gaps under this


def read_routes():
    """Return {part name: script parameters} for every part built by SCRIPT.

    partcad.yaml is rendered as PartCAD renders it: its own folder first, then
    its includePaths (the root package passes ".." for hardware/urls.j2).
    Only parameter defaults are read; a route given as `params:` on an .assy
    link would not be seen.
    """
    loader = jinja2.ChoiceLoader([jinja2.FileSystemLoader(str(V6)), jinja2.FileSystemLoader(str(V6.parent))])
    env = jinja2.Environment(loader=loader, undefined=jinja2.StrictUndefined)
    text = env.from_string((V6 / "partcad.yaml").read_text(encoding="utf-8")).render()
    parts = yaml.safe_load(text)["parts"]
    script = "parts/" + SCRIPT.name
    routes = {}
    for name, part in parts.items():
        if part.get("path") != script:
            continue
        values = {key: spec["default"] for key, spec in part["parameters"].items()}
        # A wire pair is checked as one round cable as wide as the pair (its
        # wider spread at the start is left out).
        pair = float(values["wire_pitch"]) if int(values.get("wires", 1)) == 2 else 0.0
        routes[name] = dict(
            tube_od=float(values["tube_od"]) + pair, tube_id=float(values["tube_id"]), points=str(values["points"]),
            start_fit=str(values["start_fit"]), end_fit=str(values["end_fit"]),
        )
    return routes


def centreline(points):
    """The two straight ends and the spline between them, as the part script draws them."""
    route = [cq.Vector(*[float(v) for v in p.split(",")]) for p in points.split(";") if p.strip()]
    start_dir = (route[1] - route[0]).normalized()
    end_dir = (route[-1] - route[-2]).normalized()
    spline = cq.Edge.makeSpline(route[1:-1], tangents=[start_dir, end_dir], scale=False)
    return route, spline


def samples(route, spline, step=1.0):
    pts = []
    for a, b in ((route[0], route[1]), (route[-2], route[-1])):
        n = max(2, int((b - a).Length / step))
        pts += [a + (b - a) * (i / n) for i in range(n + 1)]
    n = max(2, int(spline.Length() / step))
    return pts + [spline.positionAt(i / n) for i in range(n + 1)]


def tightest_bend(spline):
    curve = BRepAdaptor_Curve(spline.wrapped)
    first, last = curve.FirstParameter(), curve.LastParameter()
    worst = (float("inf"), None)
    for i in range(401):
        props = BRepLProp_CLProps(curve, first + (last - first) * i / 400.0, 2, 1e-6)
        k = props.Curvature()
        if k > 1e-9 and 1 / k < worst[0]:
            worst = (1 / k, props.Value())
    return worst


def nearest(a, b):
    """(distance, point of a) of the closest pair of points in two arrays."""
    d = ((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2).min(axis=1)
    i = int(d.argmin())
    return float(d[i]) ** 0.5, a[i]


def box_gap(a, b):
    """The distance between the bounding boxes of two point arrays."""
    apart = np.maximum(0.0, np.maximum(a.min(axis=0) - b.max(axis=0), b.min(axis=0) - a.max(axis=0)))
    return float(np.sqrt((apart ** 2).sum()))


def outer_radius(params):
    """The tube's widest outer radius: where it is stretched over a fitting."""
    r0, area = params["tube_id"] / 2, (params["tube_od"] / 2) ** 2 - (params["tube_id"] / 2) ** 2
    radius = params["tube_od"] / 2
    for fit in (params["start_fit"], params["end_fit"]):
        for pair in filter(str.strip, fit.split(";")):
            bore = max(r0, float(pair.split(",")[1]))
            radius = max(radius, (bore * bore + area) ** 0.5)
    return radius


def load_parts(step, cache):
    """Return {tree path: shape}, from the cache when it has been filled."""
    if cache and any(cache.glob("*.brep")):
        parts = {}
        for f in cache.glob("*.brep"):
            shape = TopoDS_Shape()
            BRepTools.Read_s(shape, str(f), BRep_Builder())
            parts[f.stem.replace("_", "/")] = shape
        return parts
    if not step:
        sys.exit("the cache is empty; pass --step to fill it")
    parts = check_overlaps.read_parts(step)
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
        for key, shape in parts.items():
            BRepTools.Write_s(shape, str(cache / (key.replace("/", "_") + ".brep")))
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--step", help="STEP export of the microlab assembly")
    parser.add_argument("--cache", type=Path, help="directory of per-part BREP files")
    parser.add_argument("--move", action="append", default=[], metavar="PATH=DX,DY,DZ", help="shift the parts under a tree path")
    parser.add_argument("--skip", nargs="+", default=[], help="tree paths to leave out")
    parser.add_argument("--only", nargs="+", default=[], help="tube names to check")
    args = parser.parse_args()

    routes = read_routes()
    unknown = [name for name in args.only if name not in routes]
    if unknown:
        sys.exit("no such tube: %s (have %s)" % (", ".join(unknown), ", ".join(routes)))
    chosen = {name: p for name, p in routes.items() if not args.only or name in args.only}
    status = 0

    lines = {}
    for name, params in routes.items():
        route, spline = centreline(params["points"])
        lines[name] = samples(route, spline)
        if name in chosen:
            length = (route[1] - route[0]).Length + (route[-1] - route[-2]).Length + spline.Length()
            radius, at = tightest_bend(spline)
            print("%-20s length %4.0f mm, tightest bend %3.0f mm at (%.0f, %.0f, %.0f)"
                  % (name, length, radius, at.X(), at.Y(), at.Z()))
            if radius < params["tube_od"]:
                print("   KINK: bend radius under the tube's diameter")
                status = 1

    print("tube-to-tube gaps under %.0f mm:" % GAP_LIMIT)
    arrays = {name: np.array([(p.x, p.y, p.z) for p in pts]) for name, pts in lines.items()}
    for a, b in itertools.combinations(routes, 2):
        if a not in chosen and b not in chosen:
            continue
        radii = outer_radius(routes[a]) + outer_radius(routes[b])
        if box_gap(arrays[a], arrays[b]) - radii >= GAP_LIMIT:
            continue
        distance, p = nearest(arrays[a], arrays[b])
        gap = distance - radii
        if gap < GAP_LIMIT:
            print("   %-20s x %-20s %5.1f mm near (%.0f, %.0f, %.0f)%s"
                  % (a, b, gap, p[0], p[1], p[2], "  CLASH" if gap < 0.1 else ""))
            if gap < 0.1:
                status = 1

    if not (args.step or args.cache):
        return status

    parts = load_parts(args.step, args.cache)
    for move in args.move:
        prefix, delta = move.split("=")
        trsf = gp_Trsf()
        trsf.SetTranslation(gp_Vec(*[float(v) for v in delta.split(",")]))
        for key in parts:
            if key == prefix or key.startswith(prefix + "/"):
                parts[key] = parts[key].Moved(TopLoc_Location(trsf))
    skipped = [k for k in parts if k.count("/") == 1 or any(k == s or k.startswith(s + "/") for s in args.skip)]
    boxes = {k: check_overlaps.bounding_box(s) for k, s in parts.items() if k not in skipped}
    print("%d parts, %d skipped" % (len(parts), len(skipped)))

    model = cqgi.parse(SCRIPT.read_text(encoding="utf-8"))
    for name, params in chosen.items():
        result = model.build(build_parameters=params)
        if not result.success:
            print("%s: BUILD FAILED: %s" % (name, result.exception))
            status = 1
            continue
        tube = result.results[0].shape.val().wrapped
        tube_box = check_overlaps.bounding_box(tube)
        margin = outer_radius(params) + 1.0
        near = [
            key for key, b in boxes.items()
            if any(b[0] - margin <= p.x <= b[3] + margin and b[1] - margin <= p.y <= b[4] + margin
                   and b[2] - margin <= p.z <= b[5] + margin for p in lines[name])
        ]
        print("%s: %d parts near its path" % (name, len(near)), flush=True)
        for key in near:
            started = time.time()
            volume, _ = check_overlaps.overlap_volume(tube, parts[key], tube_box, boxes[key])
            bad = volume < 0 or volume > MIN_VOLUME
            print("   %-10s %s %8.2f mm^3 (%.0f s)" % (key, "OVERLAP" if bad else "ok", volume, time.time() - started), flush=True)
            status = status or int(bad)
    return status


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    # OCP can crash while the interpreter tears down large shapes.
    import os
    os._exit(code)
