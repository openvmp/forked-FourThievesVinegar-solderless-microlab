"""Male 5.5 x 2.1 mm DC barrel plug on the stir motor's leads (RU-SRM), an approximation.

The stir motor comes with a red and black lead ending in this plug, which goes
into the pumps box's upper barrel jack (docs/assembly-reactor-unit.md).

Frame: origin on the jack's front face, on its axis; +Y points into the jack.

Where the values come from:
- Sleeve 5.5 mm across with a 2.1 mm bore: the plug's size.
- Everything else is scaled from docs/media/reactor-unit/
  reactor-stirring-assembly-parts.jpg against the 5.5 mm sleeve: sleeve
  12 mm long, grip 11 mm across and 20.5 mm long with one ring groove, a
  strain relief of 7.5 mm with four ribs.
- The jack's socket (barrel-jack-panel.py) is 9 mm deep, a guess. So the
  sleeve goes in `inserted` mm and the grip stands off the jack's face by the
  rest of the sleeve.
"""
import cadquery as cq

if "show_object" not in globals():
    def show_object(*args, **kwargs):
        pass

sleeve_d = 5.5
bore_d = 2.1
sleeve_length = 12.0
inserted = 9.0  # the jack's socket depth
grip_d = 11.0
grip_length = 20.5
groove_at = 6.0  # from the grip's front
groove_width = 1.0
groove_depth = 0.4
chamfer = 0.5
relief_length = 7.5
relief_d = (8.5, 6.5)  # first and last rib
ribs = 4
rib_depth = 0.6

tip = inserted - 0.1  # clear of the socket's bottom
front = tip - sleeve_length  # the grip's front face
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
