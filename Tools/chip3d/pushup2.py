import sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface
from adjust import fix, plant
d = rigio.load('/mnt/user-data/uploads/af232eda-Push_Up.fbx')
d = surface.restore(d, '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb')
T, Q = d['T'].copy(), d['Q'].copy()
for f in range(1, len(Q)):
    fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
T, Q = fix(T, Q, d['par'], d['world'], d['V'], d['ji'], d['jw'], d['short'])
T, Q = plant(T, Q, d['par'], d['world'], d['V'], d['ji'], d['jw'], d['short'])
np.savez('/home/claude/fbx/pushup2.npz', T=T, Q=Q)
