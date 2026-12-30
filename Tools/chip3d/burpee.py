"""Burpee from Mixamo, with his hands kept on top of the floor: wherever the recording pushes a hand into the floor,
that arm is re-reached so the hand sits on the floor surface (the palm turned flat while it is down)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit
from adjust import fk, skin, set_world_rot
d, T, Q = lift.load('/mnt/user-data/uploads/a9727ca2-Burpee.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); T = T.copy(); Q = Q.copy()
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
hand = {sd: np.array([n.startswith(sd+'Hand') for n in dom]) for sd in ('Left', 'Right')}
before = []; after = []
for f in range(NF):
    P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
    for sd in ('Left', 'Right'):
        low = P[hand[sd]][:,1].min(); before.append(low)
        for _ in range(3):
            if low >= -0.003: break
            W = fk(T[f], Q[f], par); Rh = W[I[sd+'Hand']][:3,:3].copy()
            pole = W[I[sd+'ForeArm']][:3,3] - (W[I[sd+'Arm']][:3,3] + W[I[sd+'Hand']][:3,3])/2
            lift.reach(d, T[f], Q[f], sd, W[I[sd+'Hand']][:3,3] + np.array([0, -low + 0.004, 0]), pole)
            set_world_rot(T[f], Q[f], par, I[sd+'Hand'], Rh)
            P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw']); low = P[hand[sd]][:,1].min()
        after.append(low)
print('hands lowest before %.3f, after %.3f' % (min(before), min(after)))
bells = []; props = []
if __name__ == '__main__':
    if os.environ.get('VIEW'):
        lows = [min(before[2*f], before[2*f+1]) for f in range(NF)]; k = int(np.argmin(lows))
        lift.view(d, T, Q, [], (k-6, k, k+6), ([[2.4,0.8,1.0],[0,0.4,0]],), 'burpee.png', W=260, H=220)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q); print('written', NF, 'frames')
