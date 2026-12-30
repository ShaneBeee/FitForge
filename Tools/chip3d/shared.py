"""Writes the shared 3D Chip files: Chip3DBody.usdz (his full mesh, skeleton and textures, standing at rest)
and Chip3DProps.usdz (one textured mesh per prop: Dumbbell, Bench, InclineBench, Chair). Each demo is then a small
Chip3D<Name>Anim.usdz written with rigio.write(..., stub=True)."""
import sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, lift
from glbmesh import load_glb
OUT = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/outputs'
d, T, Q = lift.load('/mnt/user-data/uploads/07d8912a-Idle.fbx')
rigio.write(OUT + '/Chip3DBody.usdz', d, T[:1], Q[:1])
props = []
for name, glb in (('Dumbbell', lift.DBGLB), ('Bench', lift.BENCHGLB), ('InclineBench', '/mnt/user-data/uploads/Meshy_AI_Bench_Remesh_10k_20261219_texture_remesh_tri.glb'), ('Chair', lift.CHAIRGLB)):
    G = load_glb(glb); props.append(dict(name=name, V=G['V'], pvi=G['pvi'], N=G['N'], UV=G['UV'], tex=G['tex']))
rigio.write(OUT + '/Chip3DProps.usdz', d, T[:1], Q[:1], props, stub=True, prop_tex=True)
print('ok')
