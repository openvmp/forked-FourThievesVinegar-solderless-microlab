"""Reagent syringe (RU-SYR): barrel, rubber gasket and plunger, an approximation.

The parts list links an Exel 20/25 cc luer-slip syringe with an eccentric tip
and says "20 or 30mL are standard sizes"; Exel publishes no drawing.

Where the values come from:
- Barrel 21.55 mm outside, 20.05 mm bore, 115.1 mm long with its tip: the
  20 mL luer-slip eccentric syringe (NORM-JECT, Restek 22770) in GMI's table,
  https://supplies.gmi-inc.com/?p=11955 - a different brand of the same kind.
- Finger flange, plunger and gasket proportions: scaled from a 35 cc syringe
  model (barrel 26.3 mm, flange 31.4 x 37.8 mm, thumb press 29.2 mm, gasket
  24.1 mm), which is not committed here.
- Luer-slip tip: 6 % taper on the diameter, 8 mm long, 3.93 mm across at its
  end (recalled from ISO 80369-7, NOT verified). Its offset from the barrel's
  axis (eccentric_offset) is a guess.

Parameters:
- fill_ml: liquid in the barrel; it sets where the gasket and plunger sit.

Frame: origin at the centre of the tip's end, the syringe along +Z, the
barrel's axis offset along +X by eccentric_offset.

Three solids, one per piece; they do not touch.
"""
import math

import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

fill_ml = 20.0

barrel_od = 21.55
barrel_id = 20.05
total_length = 115.1
eccentric_offset = 6.0

tip_length = 8.0
tip_end_diameter = 3.93
tip_taper = 0.06  # diameter per mm of length
tip_bore = 1.8
front_wall = 1.5

flange_x = 31.0
flange_y = 25.7
flange_thickness = 1.5

gasket_length = 9.0
gasket_clearance = 0.03
plunger_gap = 0.1
rib_thickness = 1.4
rib_reach = 9.4
thumb_diameter = 24.0
thumb_thickness = 1.7
thumb_clearance = 4.0


def cylinder(radius, z0, z1, x=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, 0).circle(radius).extrude(z1 - z0)


# Barrel: tip, front wall, body, finger flange.
tip_base_diameter = tip_end_diameter + tip_taper * tip_length
tip = (
    cq.Workplane("XY")
    .circle(tip_end_diameter / 2)
    .workplane(offset=tip_length)
    .circle(tip_base_diameter / 2)
    .loft()
)
barrel_front = tip_length
barrel_back = total_length
cavity_front = barrel_front + front_wall
barrel = (
    cylinder(barrel_od / 2, barrel_front, barrel_back - flange_thickness, eccentric_offset)
    .union(
        cq.Workplane("XY")
        .workplane(offset=barrel_back - flange_thickness)
        .center(eccentric_offset, 0)
        .ellipse(flange_x / 2, flange_y / 2)
        .extrude(flange_thickness)
    )
    .cut(cylinder(barrel_id / 2, cavity_front, barrel_back + 1.0, eccentric_offset))
    .union(tip)
    .cut(cylinder(tip_bore / 2, -1.0, cavity_front + 0.5))
)

# Gasket: its front face sits where fill_ml of liquid ends.
liquid_length = fill_ml * 1000.0 / (math.pi * (barrel_id / 2) ** 2)
gasket_front = cavity_front + liquid_length
gasket_back = gasket_front + gasket_length
gasket = cylinder(barrel_id / 2 - gasket_clearance, gasket_front, gasket_back, eccentric_offset).edges(">Z or <Z").chamfer(0.8)

# Plunger: a four-rib rod from the gasket to a thumb press clear of the flange.
plunger_front = gasket_back + plunger_gap
thumb_front = barrel_back + thumb_clearance + liquid_length
rib_a = cq.Workplane("XY").workplane(offset=plunger_front).center(eccentric_offset, 0).rect(2 * rib_reach, rib_thickness).extrude(thumb_front - plunger_front)
rib_b = cq.Workplane("XY").workplane(offset=plunger_front).center(eccentric_offset, 0).rect(rib_thickness, 2 * rib_reach).extrude(thumb_front - plunger_front)
plunger = rib_a.union(rib_b).union(cylinder(thumb_diameter / 2, thumb_front, thumb_front + thumb_thickness, eccentric_offset))

show_object(barrel, name="barrel")
show_object(gasket, name="gasket")
show_object(plunger, name="plunger")
