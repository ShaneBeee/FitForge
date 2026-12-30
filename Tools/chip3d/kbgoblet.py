"""Kettlebell goblet squat: Mixamo's Air Squat with the kettlebell (lift.kettlebell) held upright at his chest by
its horns, bell hanging below the handle, pinned to his chest bone; both fists on the sides of the handle,
thumbs up (two-bone reach each frame, following the chest)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit
from adjust import fk
d, T, Q = lift.load('/mnt/user-data/uploads/6ea47b1d-Air_Squat.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); T = T.copy(); Q = Q.copy()
sp = I['Spine2']; W0 = fk(T[0], Q[0], par)
R0 = W0[sp][:3,:3] @ world[sp][:3,:3].T
up, fwd, lat = R0 @ [0, 1.0, 0], R0 @ [0, 0, 1.0], R0 @ [1.0, 0, 0]
FWD = float(os.environ.get('FWD', '0.32')); UP = float(os.environ.get('UP', '0.04'))
KV, KF, KN, top = lift.kettlebell()
grip0 = W0[sp][:3,3] + fwd*FWD + up*UP                     # top of the handle, in front of his sternum
handle_w = 0.075
for f in range(NF):
    lift.fist(d, T[f], Q[f])
    W = fk(T[f], Q[f], par); M = W[sp] @ np.linalg.inv(W0[sp])
    for side, sx in (('Left', 1), ('Right', -1)):
        wrist0 = grip0 - up*0.07 + lat*sx*(handle_w + 0.015) - fwd*0.03
        target = (M @ np.r_[wrist0, 1])[:3]
        pole = M[:3,:3] @ (-up*1.0 + lat*sx*0.5 - fwd*0.2)
        lift.reach(d, T[f], Q[f], side, target, pole)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), M[:3,:3] @ up)
# the bell, upright, pinned to the chest bone
Rk = np.c_[lat, up, fwd]
Vw = (KV - top) @ Rk.T + grip0; Nw = KN @ Rk.T
toBind = world[sp] @ np.linalg.inv(W0[sp])
Vb = (np.c_[Vw, np.ones(len(Vw))] @ toBind.T)[:,:3]; Nb = Nw @ toBind[:3,:3].T
pvi = KF.reshape(-1)
bells = [dict(name='Kettlebell', V=Vb[pvi], pvi=np.arange(len(pvi)), N=Nb[pvi], rgb=(0.13, 0.13, 0.14), rough=0.45, metal=0.7, joint=sp)]
props = []
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, NF//4, NF//2), ([[2.6,1.1,0.9],[0,0.8,0.1]], [[0.8,1.1,2.8],[0,0.8,0.1]]), 'kbg.png', W=220, H=280)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
