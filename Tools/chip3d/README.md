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
- `pushup2.py`: builds the push-up. `bicep.py`: the standing dumbbell curl. `conc2.py`: the seated concentration curl (work in progress).
- `raster.py`: small software renderer used to check poses from several angles before sending them to the phone.

Source files used: Meshy "Athletic Man" 30k GLB, Mixamo Idle / Push Up / Bicep Curl / Male Sitting Pose FBX,
Meshy hex dumbbell, flat bench and incline bench GLBs.
