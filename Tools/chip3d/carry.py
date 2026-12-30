"""Farmer's carry (KIND=farmer, a dumbbell in each hand) and suitcase carry (KIND=suitcase, one in his right
hand, the left arm swinging as in the walk), from Mixamo's Walking played in place (the forward drift taken out,
so it loops on the spot). The loaded arms hang straight at his sides, kept clear of his swinging thighs."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit
from adjust import fk, skin
KIND = os.environ.get('KIND', 'farmer')
d, T, Q = lift.load('/mnt/user-data/uploads/05969bf3-Walking.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T) - 1                                   # the last frame repeats the first
T = T[:NF].copy(); Q = Q[:NF].copy()
drift = (fk(T[-1], Q[-1], par)[0][:3,3] - fk(T[0], Q[0], par)[0][:3,3]) * (NF/(NF-1))
for f in range(NF):
    T[f][0] = T[f][0] - drift*np.array([1, 0, 1])*(f/NF)
SIDES = [('Left', 1), ('Right', -1)] if KIND == 'farmer' else [('Right', -1)]
sp = I['Spine2']
def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab)/np.dot(ab, ab), 0, 1); return np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
P0 = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); W0 = fk(T[0], Q[0], par)
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
THIGH_R = {sd: np.percentile(seg_dist(P0[dom == sd+'UpLeg'], W0[I[sd+'UpLeg']][:3,3], W0[I[sd+'Leg']][:3,3]), 97) for sd in ('Left', 'Right')}
from glbmesh import load_glb
DBV = load_glb(lift.DBGLB)['V']; DBV = (DBV - DBV.mean(0))*(0.30/np.ptp(DBV[:,0]))
for f in range(NF):
    lift.fist(d, T[f], Q[f], tuple(s for s, _ in SIDES))
    W = fk(T[f], Q[f], par)
    R0 = W[sp][:3,:3] @ world[sp][:3,:3].T; up, fwd, lat = R0 @ [0,1.0,0], R0 @ [0,0,1.0], R0 @ [1.0,0,0]
    for side, sx in SIDES:
        S = W[I[side+'Arm']][:3,3]
        la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3]); lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
        target = S - up*(la+lb)*0.96 + lat*sx*0.09 + fwd*0.01
        for _ in range(4):
            lift.reach(d, T[f], Q[f], side, target, -fwd + lat*sx*0.3)
            lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), fwd)
            Wq = fk(T[f], Q[f], par); h = I[side+'Hand']; _, a, cb = lift.grip_bind(d, side)
            tmp = np.array([0,0,1.0]) if abs(a[2]) < 0.9 else np.array([1.0,0,0]); u = unit(np.cross(a, tmp)); w = np.cross(a, u)
            Mh = Wq[h] @ np.linalg.inv(world[h]); Vw = (DBV[::3] @ np.c_[a, u, w].T + cb) @ Mh[:3,:3].T + Mh[:3,3]
            worst = 0; push = np.zeros(3)
            for sd in ('Left', 'Right'):
                A, B = Wq[I[sd+'UpLeg']][:3,3], Wq[I[sd+'Leg']][:3,3]
                dist = seg_dist(Vw, A, B); deficit = THIGH_R[sd] + 0.012 - dist.min()
                if deficit > worst:
                    k = dist.argmin(); ab = B - A; tt = np.clip(np.dot(Vw[k]-A, ab)/np.dot(ab, ab), 0, 1)
                    away = Vw[k] - (A + tt*ab); away[1] = 0; worst = deficit; push = unit(away)*deficit
            if worst <= 0: break
            target = target + push
bells = lift.dumbbells(d, sides=tuple(s for s, _ in SIDES)); props = []
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, NF//4, NF//2, 3*NF//4), ([[2.6,1.0,1.2],[0,0.85,0]], [[0.6,1.0,2.8],[0,0.85,0]]), 'carry.png', W=200, H=280)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
