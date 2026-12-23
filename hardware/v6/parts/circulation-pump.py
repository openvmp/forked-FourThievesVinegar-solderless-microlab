"""Circulation pump (TC-PMP), rebuilt in CadQuery.

Rebuilt from circulation-pump.step in the parts repo, which this replaces. That
model has its nozzles in a row across its mounting ears. On the real pump
(marked SC3711PW, docs/media/pumps-unit/pumps-unit-box-parts.jpg and
pumps-unit-lid-open.jpg) the nozzles are in line with the ears, so the head is
turned 90 degrees here. The STEP is one solid, so PartCAD could not turn the
head alone, and turning the whole pump puts its ears through the box's wall.

Where the values come from:
- All dimensions: measured on the STEP. No drawing of the SC3711PW was found.
  VXB lists its sibling SC3701PW as 27 mm across, 60.9 mm tall with 4.75 mm
  ports, close to the STEP's 27.2, 62.0 and 4.8 mm.
- Left as the STEP has it: in the photos the real pump is longer for its
  width, and its ears sit nearer the nozzles.
- Left out: 0.05 mm steps in the barrel and the ears' small corner notches.

Frame (the STEP's): pump axis along +Z, motor at the bottom, end face of the
head at head_z; ears along X, the second nozzle nozzle_pitch toward +X.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

motor_d = 24.2
barrel_d = 27.2
motor_z = 1.8
barrel_z = 32.6
head_z = 62.0
ear_x = 19.5
ear_d = 7.0
nozzle_pitch = 9.5
barb_d = 4.8
barb_shank_d = 3.8
nozzle_base_d = 5.0
nozzle_bore_d = 2.0


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(d / 2).extrude(z1 - z0)


def revolved(points, x=0.0):
    """Solid of revolution about Z at x, from (radius, z) points."""
    return cq.Workplane("XZ").polyline(points).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate((x, 0, 0))


# Motor: can with a recessed rear face, bearing boss and two terminals.
body = cyl(motor_d, motor_z, barrel_z).cut(cyl(motor_d - 0.8, motor_z, 2.7))
body = body.union(revolved([(0, 0), (2.65, 0), (3.15, motor_z), (3.15, 2.7), (0, 2.7)]))
for side in (-1, 1):
    terminal = (
        cq.Workplane("XZ", origin=(side * 9.05, 0.2, 0))
        .moveTo(-1.05, 2.7).lineTo(-1.05, -0.45).threePointArc((0, -1.5), (1.05, -0.45)).lineTo(1.05, 2.7).close()
        .extrude(0.4)
        .cut(cq.Workplane("XZ", origin=(side * 9.05, 1, -0.4)).circle(0.4).extrude(2))
    )
    body = body.union(terminal)

# Barrel and head, with the cover's three screw recesses.
body = body.union(cyl(barrel_d, barrel_z, head_z).faces("<Z or >Z").edges().fillet(0.5))
for angle in (60, 180, 300):
    recess = cyl(3.8, 59.0, head_z + 1, 11.5).union(cq.Workplane("XY", origin=(13.5, 0, 59.0)).rect(4.0, 3.8).extrude(4.0))
    body = body.cut(recess.rotate((0, 0, 0), (0, 0, 1), angle))

# Ears: web, rounded end, screw hole with a pocket below, recess on top.
for side in (-1, 1):
    x = side * ear_x
    recess = cq.Workplane("XY", origin=(side * 15.7, 0, 50.0)).rect(2.8, 5.0).extrude(2.0).cut(cyl(ear_d, 49.0, 53.0, x))
    ear = (
        cq.Workplane("XY", origin=(side * 15.5, 0, 47.2)).rect(8.0, ear_d).extrude(4.8)
        .union(cyl(ear_d, 45.4, 52.0, x))
        .cut(cyl(5.0, 45.4, 48.4, x)).cut(cyl(3.0, 48.4, 52.0, x)).cut(recess)
    )
    body = body.union(ear)

# Nozzles: base, shank and one barb.
for x in (0.0, nozzle_pitch):
    nozzle = revolved([
        (nozzle_bore_d / 2, head_z - 0.5), (nozzle_base_d / 2, head_z - 0.5), (nozzle_base_d / 2, 64.0),
        (barb_shank_d / 2, 64.2), (barb_shank_d / 2, 67.8), (barb_d / 2, 67.8), (1.75, 72.3), (nozzle_bore_d / 2, 72.3),
    ], x)
    body = body.union(nozzle).cut(cyl(nozzle_bore_d, head_z, 73.0, x))

show_object(body)
