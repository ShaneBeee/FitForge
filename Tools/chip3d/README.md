# Chip 3D tools

Python scripts used to turn Meshy models and Mixamo animations into the `Chip3D*.usdz` files in `FitForge/Resources`.
They need Python 3 with numpy, Pillow and scipy. File paths inside the scripts point at the chat upload folder they
were written in; change them to wherever the source files live.

- `glb2obj_cm.py`: Meshy GLB -> OBJ + MTL + texture in centimetres (zip them and upload the zip to Mixamo).
- `fbxparse.py`: reads binary FBX files.
- `rigio.py`: loads a Mixamo FBX (skeleton, skinned mesh, animation; converts cm to m) and writes a RealityKit USDZ
  (skeleton, animation, skinned body, props pinned to bones, textured materials).
- `surface.py`: swaps Meshy's own surface (smooth normals, colour texture, normal map) back onto the Mixamo mesh.
- `glbmesh.py`: loads a Meshy prop GLB (dumbbell, bench) with its textures.
- `adjust.py`: push-up fixes (shallower rep so the chest clears, hands and shoes grounded, hands planted flat, arms reach them).
- `pushup2.py`: builds the push-up. `bicep.py`: the standing dumbbell curl. `conc2.py`: the seated concentration curl (work in progress). `goblet.py`: the bodyweight and goblet squats from Air Squat. `hang.py`: the dead hang with its bar. `lift.py`: shared helpers for hand-animated dumbbell work (fists, arm and leg reaches, grips, dumbbells, bench, clearance check, preview renders). `row.py`: bent-over row. `lunge.py`: reverse lunges and split squat (KIND=lunge or split, MODE=bw or db). `press.py`: floor and bench press (KIND=floor or bench). `ohp.py`: standing overhead press. `onearm.py`: supported one-arm row. `prone.py`: chest-supported row. `incline.py`: incline and decline press (KIND=incline or decline). `seated.py`: seated shoulder press. `lunge.py` KIND=bulgarian: Bulgarian split squat. `fit.py` and `runfit.py`: work out each demo's camera so every frame of the move, props included, fits the card with a margin.
- `raster.py`: small software renderer used to check poses from several angles before sending them to the phone.

Source files used: Meshy "Athletic Man" 30k GLB, Mixamo Idle / Push Up / Bicep Curl / Male Sitting Pose FBX,
Meshy hex dumbbell, flat bench and incline bench GLBs.

- `shared.py`: writes the shared `Chip3DBody.usdz` and `Chip3DProps.usdz`. `slim.py <in> <out>`: turns each finished all-in-one demo file into its small `...Anim.usdz` (animation, skeleton and prop shapes kept exactly; body replaced by a one-triangle stand-in; textures dropped). New demos can also be written directly with `rigio.write(..., stub=True)`.
- `arms.py` (KIND=lateral, front, hammer, arnold, upright; overhead is experimental): standing dumbbell arm work on the Idle. `calf.py` (MODE=bw or db): calf raises. Write the full file with WRITE=..., then run `slim.py` on its folder to make the app's `...Anim.usdz`.
- `raw.py` (RAW=<fbx>, LIFT=<m>): a Mixamo animation as recorded. `plank.py`: forearm plank from the high plank. `burpee.py`: burpee with hands kept on the floor. `carry.py` (KIND=farmer or suitcase): carries on the walk, in place.
- `kb.py`: kettlebell swing, with the kettlebell mesh built in code (`kettlebell()`), swing capped at chest height (CAP).
- `kbgoblet.py`: kettlebell goblet squat. `pullup.py` (KIND=pullup, chinup, negative, scapular, kneeraise, legraise): pull-up bar demos from the dead hang.
- `lying.py` (KIND=fly, inclinefly, skull): lying dumbbell arm work on the press set-ups. `bridge.py` (KIND=bridge, dbbridge, slbridge): glute bridges.
- `hinge.py` (KIND=rdl, slrdl, reversefly): the hinge group from the Overhead Squat's standing and hinged frames.
- `band.py` (BAND=pullup, bridge): resistance bands as stretching props, skinned to up to four bones per vertex, fitted over every frame. `rigio.write` accepts per-vertex `ji`/`jw` on a prop for this.
- `pushvar.py` (KIND=closegrip, knee): push-up variations.
- `retime.py src dst HOLD`: holds the lowest-hips frame of an Anim file for HOLD extra frames (pause reps).
- `lift.chair(x, z, yaw)`: the gym chair (seat top 0.40 m, front faces +z unturned). `sitstand.py`: chair sit-to-stand. `plank.py FEET=0.427`: decline plank. `pushvar.py KIND=decline`: decline push-up and KIND=incline (hands on the flat bench, across in front of him).
