# AGENTS.md

Notes for agents and contributors working on the PartCAD model of the MicroLab.

## Layout

- `partcad.yaml` (root) declares the package and imports `hardware/v6` as the `v6` package, with `includePaths: [".."]` so it can read `hardware/urls.j2`.
- `hardware/v6/partcad.yaml` defines the sketches, interfaces, parts and assemblies.
- `hardware/v6/parts/` holds the CadQuery part scripts. The `.assy` files in `hardware/v6/` place parts by connecting their ports.
- `docs/microlab-parts-list.xlsx` is the bill of materials. Its part IDs (e.g. `TC-CTB`) are not linked to PartCAD part names.

## Running PartCAD

Run `pc` from the repository root. From `hardware/v6` the `urls.j2` import fails.

- Parts: `pc qual test v6:<part>`, `pc render -t png -O <dir> v6:<part>`.
- A PartCAD without partcad/partcad#828 needs `--assembly` (`-a`) for an assembly: `pc test --assembly v6:<assembly>`, `pc export -a -t step -O <dir> v6:<assembly>`, or it says "not found". With it, the kind is found by name and the flag is optional. `pc render` does not work for assemblies here.
- `pc` keeps a daemon (`partcad_service_json_rpc`, started from the miniconda Python) that holds built shapes in memory. If an export still shows a part as it was before you edited its script, stop that process and export again.
- Parameters in `partcad.yaml` reach CadQuery scripts only with partcad's CQGI fix for Python 3.14 (branch `fix/cqgi-parameters-python-3.14`). Without it every script builds with its own defaults, so the three `panel-connector-*` parts all come out as the 8-pin one.
- Custom parts with no supplier fail the `manufacturability` check. Until a part has a purchase or manufacturing definition, mark it `manufacturable: false` with a TODO.

## Ports and placement

- A port is `[[x, y, z], [rotation axis], angle]`: the port frame is rotated by `angle` degrees about the axis. The middle element is not the direction the port faces. To flip a part along Z, toggle its port's rotation about X between 0 and 180.
- Which way a port offset moves the mated part depends on both ports' frames. Measure the result of every offset change instead of reasoning out its sign.
- With `connectPorts` and the part's own port at `[[...], [0, 0, 1], 0]`, the parent port's rotation sets the part's orientation: 180 about `[-0.71, -0.71, 0]` leaves it unrotated, 180 about `[0.71, -0.71, 0]` turns it 180 degrees about Z, 180 about `[0, 1, 0]` turns it +90 about Z (measured). To build a child in its parent's frame, give the parent a port `[[0, 0, 0], [0, 0, 1], 0]` and the child `[[0, 0, 0], [-0.71, -0.71, 0], 180]`.
- Write port offsets to 0.1 mm. Part dimensions aren't always whole tenths (the jar flanges are 2.54 mm thick), so faces that should touch can't always meet exactly. Round toward a small gap, never toward a crossing: a gap under 0.1 mm bounds no volume, while a crossing of even 0.01 mm shows up as an overlap.
- The PartCAD viewer may show an assembly upright or upside down. Don't judge orientation from a screenshot alone.
- A `connect` whose two interfaces name their ports differently (e.g. `m60-jar-threaded-top` and `m60-jar-threaded-lid`) logs "Peer port auto-detection has failed" and puts the part's port on the target's origin, ignoring the target port's location. Use `connectPorts` with the full generated port names (`<instance>-<inherited port>`, e.g. `jar-lid-jar-lid-m60-threaded`). The jars in `reactor-unit-reactor-core.assy` are connected this way.

## Checking overlaps

Check cheapest first, with `hardware/tools/check_overlaps.py` (needs a Python with CadQuery's OCP):

1. Bounding-box screen of every part pair on a STEP export, in seconds.
2. Exact overlap volumes for the pairs involving the parts you changed: `--parts <tree paths>`. Do this after every edit.
3. Before committing: `--full`, which measures all candidate pairs and runs `pc qual test --assembly -f interference`.

`check_overlaps.py` records each pair's time and volume in `hardware/tools/.timings/<assembly>.json` (not committed). `--slowest` lists the slowest recorded pairs; `--skip-slower 60` leaves out pairs that took over 60 s last time and lists them with their last volume. A pair whose part changed is measured again. Don't skip pairs before a commit that touches them.

The scripts measure overlaps with a fuzzy value of 0.001 mm. Without it OCC returned an empty result for the stir rod mount's screws against the manifold core, where `pc qual test` finds 3.6 and 4.1 mm³. Where the fuzzy boolean comes out with a negative volume (faces that touch, such as the reactor core's outer jar on its lower flange), they use the plain one. If the scripts and `pc qual test` ever disagree, `pc qual test` is the reference.

A boolean with a screw's thread is slow (80 s and more against a hole wall), and a swept cable's plain bounding box reaches 100 mm past it. So `check_overlaps.py` screens candidate pairs again with boxes that follow the surfaces, cuts a long part to the region where the two boxes meet, and measures a threaded part first through two stand-ins without thread faces: one just outside the crests, one just inside the roots. An overlap the inner stand-in decides is reported as "at least" its volume; `pc qual test` gives the exact one. A crest grazing a wall (the stir rod mount's 3.0 mm holes) still takes the exact boolean, about 20 s.

The STEP export loses instance names. Parts are listed by tree path (e.g. `1/3/16`), in the order of the `.assy` links. Use `--list` to identify them.

## Tubes

The routes of the `tube-*` parts and the cables (`thermistor-cable`, the MicroLab cables' wraps, `stir-motor-wire`) are the `tubes` list in `hardware/v6/partcad.yaml`: part name, parts list ID, outer and inner diameter (0 for a solid cable), the fittings at each end, points. A fitting is the radius of what the tube is pushed onto, by distance from the tube's end (`copper`, `barb` and `reducer` at the top of the list); over it the bore follows that radius and the wall thins, keeping its cross-section. An entry in `pairs` becomes two round wires side by side (a bonded lead), laid in a frame that does not twist; `check_tubes.py` checks it as one cable as wide as the pair. Check them with `hardware/tools/check_tubes.py` (needs a Python with CadQuery, jinja2 and PyYAML; it renders `partcad.yaml` as PartCAD does):

1. With no arguments: each tube's length, tightest bend and gaps to the other tubes, in seconds. Do this after every route edit. Keep bends at or above the tube's diameter.
2. `--step <microlab export> --cache <dir>`: exact overlaps with the parts near each tube's path. `--move 1/2=dx,dy,dz` tries a new unit position without another export. An overlap with a peristaltic pump takes about 8 minutes to measure, so run tubes in separate processes with `--only`.

Lay turns out on arcs: waypoints placed by eye give kinks. `hardware/tools/step_features.py` lists a STEP file's cylinders and faces, to find nozzles and holes.

## Routed parts

Tubes and the thermistor cable are routed parts: solids swept along a list of points (`parts/silicone-tube.py`), drawn in the `microlab` frame. PartCAD has no part type whose shape follows two connected ports: every part is built in its own frame before it is placed. So a routed part is rigid, and moving either end means redrawing its route.

Decision (2026-11-18): where a route ends at a port, the end point is a Jinja variable at the top of `hardware/v6/partcad.yaml`, used by the route and by every port at that point. Those are `probe_top`, `usb_upper`, `usb_lower` and `dongle_length` for the thermistor, and `conn8_cu`, `conn8_pumps`, `fanout8`, `conn12_cu`, `conn12_pumps` and `fanout12` for the MicroLab cables, and `motor_leads`, `stir_jack` and `stir_plug` for the stir motor's lead, with the macro `xyz(point, dx, dy, dz)` writing them out. Moving an end means editing one variable; the waypoints in between are still written by hand and checked with `check_tubes.py`. The tubes' ends are still literal points, because none of them ends at a port yet.

Other options:

1. Not taken: the route as `params:` on its `.assy` link. It would sit next to the parts it joins, but still be written by hand, and `check_tubes.py` reads only the defaults in `partcad.yaml`.
2. Follow-up: a routing tool in `hardware/tools/`. It would read an export, find the two ports a route joins, draw a route between them that keeps clear of nearby parts (with `check_tubes.py`'s checks), and write the points back into `partcad.yaml`. It would cover all the tubes, so moving a unit means re-running it.
3. Follow-up, upstream: a routed part type in PartCAD, built after placement from two connected ports (a second build pass). Only this would let a cable follow both of its ends. Proposed upstream as partcad/partcad#975.

## Sweeps

- A `type: sweep` part sweeps a sketch along one Bezier curve built from its `axis` points, starting at the sketch origin. More points raise the curve's degree; they don't add separate sections, so a sweep can't have exactly straight segments joined to an arc.
- A curved path with exactly vertical end tangents crashes OCC's pipe sweep. Tilt the control points slightly (0.5 mm in X works).

## Design constraints

- Reactor core: the outer jar is upright, with its rim against the manifold lid's underside and its band resting on the upper neck flange. The two neck flanges clamp the stand's C-part (8 mm thick). The inner jar hangs from its band under the manifold core.
- `parts/mason-jar-32oz-wide-mouth.py` is shared by the reactor core's outer jar and the cooling and heating units' jars (`TC-JAR` is 32 oz).
- Stir paddle: it must not touch the inner jar's bottom or sides (`docs/assembly-reactor-unit.md`). Its `paddle_length` and `shaft_length` are part parameters; the builder cuts the real shaft to fit. The 29 mm blades are wider than the jar's mouth (r 27.5): the manifold goes in tilted at least 25 degrees and straightens inside, as `parts/stir-rod.py` describes.

## Known issues

- `stir-rod`, `stir-rod-motor` and `stir-rod-coupler` are CadQuery approximations with guessed dimensions, not models of the linked products. `stir-rod.py` says where each value comes from.
- The pumps box's front slot sits 2 mm higher than its side slots allow for part C's tab. C is raised 2.1 mm (H `eye-front-1`, with the stand's `core-holder`) and floats about 1.85 mm above its seat on H.
- The peristaltic pump model (`peristaltic-pump.step`) disagrees with the pumps box, which is the built 4TV design:
  - The peristaltic pump's hole pattern is 37.5 x 54 mm against the box's 37.9 x 55, so its lower M3 screws cut into the hole walls. `pc qual test` skips these screws as invalid solids. The box's holes are 3.24 mm across, 0.12 mm of play per side for an M3 screw, and the model's sit 0.2 mm (across) and 0.5 mm (up) off them. Probably an error in the model, not a deliberate offset; not checked against a real pump.
  - The peristaltic pump's tube stubs are 8 x 4.4 mm; a retailer listing gives the DP-520-48S's tube as 10 x 6 mm (unverified).
  - The fix belongs in the parts repo's STEP file.
- The peristaltic pumps stand 1 mm off the box's front: their head screws stick out 1 mm behind the mounting plate.
- The control box holds the Pi by four corner posts with catches, built for the Pi 3 Model B the docs call for (`CU-RPI`). The model uses `rpi4b`, the only Pi in the PartCAD index. The Pi 4's front USB stack sticks out 3 mm past the board edge, but the post's inner face is only 1.5 mm past it, so they overlap by 10 mm³. The Pi can't shift to clear it. Whether a real Pi 3's Ethernet jack in that corner clears the post is unmeasured.
- The flat lid's left screw hole is at (-90.5, -88.5) in its STEP, not the mirror of the right one at (91, -89), so it sits 0.7 mm off the box's hole. The screw follows the box's hole and cuts 0.34 mm³ of the lid.
- The control unit's boards and connectors (`relay-board`, `stepdown-converter`, `cnc-shield`, `rpi-lcd-35`, `lever-connector`, `panel-connector-*`, `usb-panel-socket`, `barrel-jack`) are CadQuery approximations. Outlines come from the cases and box cut-outs they fit; their scripts say what is measured and what is guessed.
- The relay case, the converter case and the lever connector are placed only in the flat box, the one the build guide describes. The regular box's floor holes fit none of them.
- The docs screw the converter case to the flat box's floor, but the box has no hole there, so the case rests unscrewed. The lever connector's two screws are left out: 12 mm M3 screws through its (guessed) 3 mm ears would come out under the floor.
- `cold-unit-tube` and `hot-unit-tube` are CadQuery approximations of the hand-bent coils; their scripts say where each value comes from.
- The `tube-*` parts (`parts/silicone-tube.py`) are approximations of flexible tubing. Each route is a list of points in the `microlab` assembly's frame, drawn for the unit positions in `microlab.assy`; moving a unit means redrawing its tubes. The circulation tubes match the docs' 16 in and 8 in lengths. The reagent tubes' lengths are guessed; each starts on a `barbed-reducer` (below).
- The 8- and 12-pin MicroLab cables (assemblies `cable-8pin` and `cable-12pin`: `cable-<n>pin-wrap`, `panel-plug-<n>`, `cable-fanout-<n>`) are approximations. The wrap is the assembly's root, drawn in the microlab frame; the plug and fan-out at each end hang off its ports, on the 8-pin sockets' faces. Those hold for the flat control box only. The plug (`parts/panel-terminal-plug.py`) is scaled from the docs' photos to fit `panel-connector-*`. The fan-out (`parts/cable-fanout.py`) follows `cable-ends.jpg`: each flat 4-wire cable runs on as a bonded strip and splits into single wires 15 mm before the plug. The 8-pin wrap is 12 mm across and 665 mm long, the 12-pin one 13 mm and 617 mm, so with the fan-outs both come to the docs' 2.5 ft of wire. The 12-pin fan-out is 80 mm: shorter, its outer strips gave empty booleans. The two cables lie 5 mm apart on the table.
- The stir motor's lead (assembly `stir-motor-cable`: `stir-motor-wire`, `barrel-plug`) is an approximation from `docs/media/reactor-unit/reactor-stirring-assembly-parts.jpg` and `reactor-unit-assembled.jpg`. The wire is a red and black pair of 1.6 mm wires, the root of the assembly, drawn in the microlab frame. It starts on the motor model's two terminal stubs, 6 mm apart, and closes to a bonded pair over 13 mm; the heat shrink over the joints is left out. It arches 157 mm over `tube-cool-coil-to-core` into the plug; the photo suggests 180 to 200 mm, measured against the motor. The plug (`parts/barrel-plug.py`) has the common 9.5 mm sleeve and sits against the jack, whose socket is 10 mm deep (both guesses); its grip and strain relief keep the photo's proportions. Moving the reactor core or the pumps box means redrawing the wire.
- The thermistor (assembly `thermistor`: `thermistor-probe`, `thermistor-cable`, `thermistor-dongle`) is an approximation. The cable is the assembly's root and is drawn in the microlab frame; the probe and dongle hang off its ports. The assembly implements `usb-a-plug` and plugs into the `control-unit` assembly's `usb-lower` (`usb-a-receptacle`). Those receptacle ports hold for the flat profile only, and moving either unit means redrawing the cable; the parts list names no model. The probe is a 6 x 50 mm sleeve, the cable 3.5 mm, the dongle 18 x 9 x 40 mm, all guessed from typical USB DS18B20 listings. Only the manifold core's holes reach the inner jar, so the cable shares the back hole with `tube-reagent-pump-y`: 8 mm tube, 3.5 mm cable and 0.3 mm between them in the 12 mm hole. A 4 mm cable would not fit. That tube ends at the core's underside so the sleeve can hang beside it, tip 6.6 mm above the stir paddle's blades. The dongle is the blue USB-A stick of `docs/media/ML_case_cabled.jpeg`, its body sized from that photo; its plug sits in the lower socket's USB-A receptacle. Opening (12.5 x 5.12 x 8.88 mm) and plug shell (12.0 x 4.5 mm) are from Wikipedia's USB hardware dimensions table; the receptacle's tongue and the plug's insert are derived to fit them, and the four contact positions are unverified.
- The circulation pump (`parts/circulation-pump.py`) is a CadQuery rebuild of the parts repo's `circulation-pump.step`, with the same dimensions but its nozzle head turned 90 degrees. The STEP has its nozzles in a row across the mounting ears; the docs and the photos (`docs/media/pumps-unit/pumps-unit-complete-rear.jpg`, `pumps-unit-lid-open.jpg`) have them top and bottom, in line with the ears. The STEP is one solid, so PartCAD could not turn its head alone, and turning the whole pump pushed its ears through the box's front wall. The pump now lies inside the box, 0.1 mm off the side wall, with only its nozzles in the 27 mm hole, as in the photos; its 27.2 mm barrel used to go through that hole. The top nozzle goes to the manifold, the bottom one to the coil (`docs/operation.md`). The photos' pump (marked SC3711PW) is longer for its width, with its ears nearer the nozzles; that is not modelled.
- Each circulation pump is held by a zip tie (`parts/pump-zip-tie.py`), as the photos show: round the motor just behind the pump body and through the front wall's two holes. The build guide's text calls for the manufacturer's hardware and two 16 mm M3 screws instead, which no photo shows, and the parts list has no zip ties. The strap's sizes are guessed. The pump's height follows its side hole, so the motor stands 2.9 mm off the front wall, where a real tie would pull it closer.
- The circulation pump model's barbs are no wider than the 7 x 5 mm tube's bore: a 4.8 mm ridge and a 5.0 mm base. A real barb for 5 mm tubing is wider than the bore, so that it grips. The tubes reach the barb's base, against the pump body, and their `barb` fitting stretches them only to 5.06 mm, so no sleeve shows there. The rebuild keeps the STEP's sizes; `barb_d` in the script changes the ridge.
- The stir rod mount's left and right screw holes sit about 0.7 mm off the manifold core's, so those two screws cut the core's hole walls (3.6 and 4.1 mm³). The mount is placed by its back hole, which lines up. The fix belongs in the parts repo's STEP files.
- The 32 oz jar (`parts/mason-jar-32oz-wide-mouth.py`) is 92 mm across, a guess within the 90 to 100 mm of real 32 oz wide-mouth jars. Its shoulder starts at 120 mm so the neck still passes the stand's flanges (r 41.5) and C-part (r 42).
- The pump-to-core circulation tubes go "down a couple inches below the liquid's surface" (`docs/operation.md`): they bend out past the inner band, between it and the outer jar's wall (0.9 mm each side), and hang to z 75. Their outside loops are shorter so they stay 16 in. The coil-to-core tubes, for which the docs ask nothing, still end 45 mm below the lid's top: at 16 in they can't reach past the band, because their route has to pass over the pump-to-coil tube.
- The stir rod mount's screw holes are 3.0 mm across, the same as the M3 thread (the lid's and core's are 3.2 mm), so each of its three screws overlaps it by 3.7 to 4.0 mm³ along the thread. The fix belongs in the parts repo's STEP file.
- The inner jar (`parts/mason-jar-6oz-regular-mouth.py`) is a shaped approximation that keeps the earlier model's 81 mm height; the parts list names no jar, and Ball's quilted half-pint (6 oz to the neck) is about 98 x 70 mm. Its 61 mm finish and thread fit the inner band (`mason-jar-band-regular-mouth.py`), which keeps the earlier model's 61 mm thread (a real regular-mouth band is 70 mm) but is widened inside and lengthened so the manifold core's 66 mm disc is clamped between its flange and the jar's rim, as the docs describe. The jar's thread is phased to the band's for their current ports; `thread_start` in the script says how to measure it again.
- The syringes (`parts/syringe.py`) are an approximation of the parts list's Exel 20/25 cc luer-slip syringe with an eccentric tip, which has no published drawing. The barrel's sizes are a comparable 20 mL syringe's (NORM-JECT, GMI's table); the flange, plunger and gasket are scaled from a 35 cc model that is not committed because its licence is unknown. The tip's taper and offset are unverified. Each syringe connects to its pump's `syringe` port, 6 mm into the upper tube stub: as deep as the luer taper goes and still stays 0.05 mm inside the pump model's rigid 4.4 mm bore. In the photos the tip goes further in and the tube flares round it; the pump model's stub can't stretch. The coat hanger (`coat-hanger`, RU-SUP) is a 2.2 mm wire built in the pumps box's frame: its ends go 20 mm into the 3 mm holes at the top corners of the box's front, it comes forward 11 mm and rises to a bar 56 mm above the holes, as in `syringe-supports.jpeg`. The barrels rest 0.1 mm off it, pump-x's against its left leg, each held by a 16 x 1.5 mm strap round the barrel and the wire (guessed from the photo), built in the same script from the barrels' axes as measured in an export: moving the pumps or the syringes means measuring them again. `fill_ml` sets the plunger: pump-x's syringe is empty, pump-y's and pump-z's hold 10 mL (set in `reactor-unit-pumps-box.assy`).
- The reagent tubes are joined to the peristaltic pumps by `barbed-reducer` (`parts/barbed-reducer.py`), a part that is **not in the 4TV instructions or parts list**. The build guide only says to attach 8 x 5 mm tubing (`SP-STB`) to each pump, and the photos show no joint. The pump's own tube can't go into an 8 x 5 tube or over it: the pump model's stub is 8 x 4.4 mm, and a retailer listing gives the DP-520-48S's tube as 10 x 6 mm. A straight barbed reducer is the usual way to join them. Its sizes are guessed: the pump-side barb fits the model's 4.4 mm bore (a 10 x 6 tube would take a 6 mm barb), the reagent-side barb is for 5 mm tubing. It hangs off the pump's `outlet` port, the end of its lower tube stub.
- `hot-unit-heater` is a single solid of about 1300 faces. Exact booleans against it can take minutes; screen with plane sections first.

## Conventions

- Keep comments in `partcad.yaml` and `.assy` files short.
- Keep commit messages concise: a short subject and at most a few short body lines.
- Never commit API keys or local output such as `rendered/`.
