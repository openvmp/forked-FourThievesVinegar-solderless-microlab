"""Male 5.5 x 2.1 mm DC barrel plug on the stir motor's leads (RU-SRM), an approximation.

The stir motor comes with a red and black lead ending in this plug, which goes
into the pumps box's upper barrel jack (docs/assembly-reactor-unit.md).

Frame: origin on the jack's front face, on its axis; +Y points into the jack.

Where the values come from:
- Sleeve 5.5 mm across with a 2.1 mm bore: the plug's size.
- Sleeve 9.5 mm long: standard 5.5 x 2.1 plugs are 9.5 to 10 mm, long-shaft
  ones 11, 12 or 14 mm. The photo reads about 12 mm, but at an angle, and
  the assembled photo shows the plug seated in a standard panel jack; the
  plug goes in until its grip meets the jack's face.
- The rest keeps the proportions of docs/media/reactor-unit/
  reactor-stirring-assembly-parts.jpg, scaled to the sleeve: grip 11 mm
  across and 16.5 mm long with one ring groove, a strain relief of 6.5 mm
  with four ribs. The photo is taken at an angle, so these are rough.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

sleeve_d = 5.5
bore_d = 2.1
sleeve_length = 9.5
grip_d = 11.0
grip_length = 16.5
groove_at = 5.0  # from the grip's front
groove_width = 1.0
groove_depth = 0.4
chamfer = 0.5
relief_length = 6.5
relief_d = (8.5, 6.5)  # first and last rib
ribs = 4
rib_depth = 0.6

front = -0.1  # the grip's front face, just clear of the jack's
tip = front + sleeve_length
back = front - grip_length - relief_length

# Outline in (radius, y), revolved about Y: sleeve, grip, ribbed relief.
r_grip = grip_d / 2
g0 = front - groove_at
outline = [
    (bore_d / 2, tip), (sleeve_d / 2, tip), (sleeve_d / 2, front),
    (r_grip - chamfer, front), (r_grip, front - chamfer),
    (r_grip, g0), (r_grip - groove_depth, g0), (r_grip - groove_depth, g0 - groove_width), (r_grip, g0 - groove_width),
    (r_grip, front - grip_length),
]
pitch = relief_length / ribs
for i in range(ribs):
    r = relief_d[0] / 2 + (relief_d[1] - relief_d[0]) / 2 * i / (ribs - 1)
    y0 = front - grip_length - i * pitch
    outline += [(r, y0), (r, y0 - 0.6 * pitch), (r - rib_depth, y0 - 0.6 * pitch), (r - rib_depth, y0 - pitch)]
outline += [(0, back), (0, front), (bore_d / 2, front)]

plug = cq.Workplane("XY").polyline(outline).close().revolve(360, (0, 0, 0), (0, 1, 0))

show_object(plug)
