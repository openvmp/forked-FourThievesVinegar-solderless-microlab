"""Straight barbed reducer joining a peristaltic pump's tube to a reagent tube.

NOT IN THE 4TV INSTRUCTIONS. The build guide only says to attach one piece of
8 x 5 mm silicone tubing (SP-STB) to each peristaltic pump, and no photo shows
how. This fitting is the usual way to join two tubes of different bore, added
here so that the reagent tubes have something to sit on.

Where the values come from:
- Reagent side: a barb for 5 mm bore tubing, ridges 5.3 mm across, under the
  bore so the model's tube (stretched to 5.5 mm over it) does not touch it.
  A real barb's ridges are wider than the bore, so that it grips.
- Pump side: sized to the pump model's stub, whose bore is 4.4 mm (ridges
  4.2 mm). A retailer listing gives the DP-520-48S's own tube as 10 x 6 mm,
  which would take a 6 mm barb; the pump model is from the parts repo.
- Lengths, collar and bore are typical of such fittings, guessed.

Frame: origin on the pump stub's end face, on its axis; +Z out of the stub,
toward the reagent tube. The pump-side barb is at z < 0, the collar from 0 to
collar_length, the reagent-side barb above it.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

bore_d = 2.5
collar_d = 7.5
collar_length = 2.0
# (ridge diameter, shank diameter, tip diameter, length)
pump_barb = (4.2, 3.6, 3.4, 9.0)
tube_barb = (5.3, 4.8, 4.5, 10.0)
ridge_length = 4.0


def barb_outline(barb, z0, sign):
    """Outline points (r, z) of a barb from the collar face at z0 to its tip.

    Each ridge is a cone that narrows toward the tip and steps down sharply on
    the collar side, so the tube slides on easily and does not slide off.
    """
    ridge, shank, tip, length = tuple(v / 2 for v in barb[:3]) + (barb[3],)
    pts = [(shank, z0), (shank, z0 + sign * 1.0)]
    z = 1.0
    while z + ridge_length <= length + 1e-6:
        pts += [(ridge, z0 + sign * z), (shank if z + ridge_length < length else tip, z0 + sign * (z + ridge_length))]
        z += ridge_length
    if z < length:
        pts.append((tip, z0 + sign * length))
    return pts


pump_side = barb_outline(pump_barb, 0.0, -1)
tube_side = barb_outline(tube_barb, collar_length, 1)
r_bore = bore_d / 2
outline = (
    [(r_bore, pump_side[-1][1])]
    + pump_side[::-1]
    + [(collar_d / 2, 0.0), (collar_d / 2, collar_length)]
    + tube_side
    + [(r_bore, tube_side[-1][1])]
)

# Revolve the (r, z) outline about Z: on the XZ workplane, local y is world Z.
result = cq.Workplane("XZ").polyline(outline).close().revolve(360, (0, 0, 0), (0, 1, 0))

show_object(result)
