"""Standing dumbbell overhead press. Body: Mixamo's Idle (breathing, small sway), three reps per idle loop.
Arms pressed by hand from the shoulders to locked out overhead, palms forward, following his chest as he sways."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk
d, T, Q = lift.load('/mnt/user-data/uploads/07d8912a-Idle.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); REP = NF/3; T = T.copy(); Q = Q.copy()
def phase(f):          # 0 = dumbbells at the shoulders, 1 = locked out overhead
    f = (f % REP) * 90/REP
    if f < 8: return 0.0
    if f < 30: return smooth((f-8)/22)
    if f < 40: return 1.0
    if f < 75: return 1 - smooth((f-40)/35)
    return 0.0
sp = I['Spine2']; W0 = fk(T[0], Q[0], par)
R0 = W0[sp][:3,:3] @ world[sp][:3,:3].T
up, fwd, lat = R0 @ [0, 1.0, 0], R0 @ [0, 0, 1.0], R0 @ [1.0, 0, 0]
BOT_UP = float(os.environ.get('BOT_UP', '0.06')); BOT_OUT = float(os.environ.get('BOT_OUT', '0.13')); BOT_FWD = float(os.environ.get('BOT_FWD', '0.08')); TOP_OUT = float(os.environ.get('TOP_OUT', '0.10')); TOP_FWD = float(os.environ.get('TOP_FWD', '0.06'))
spots = {}
for side, sx in (('Left', 1), ('Right', -1)):
    S = W0[I[side+'Arm']][:3,3]
    la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3])
    lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
    spots[side] = (S + up*BOT_UP + lat*sx*BOT_OUT + fwd*BOT_FWD, S + up*(la+lb)*0.95 + lat*sx*TOP_OUT + fwd*TOP_FWD, sx)
miss = 0
for f in range(NF):
    lift.fist(d, T[f], Q[f]); s = phase(f)
    M = fk(T[f], Q[f], par)[sp] @ np.linalg.inv(W0[sp])
    for side, (bot, top, sx) in spots.items():
        target = (M @ np.r_[bot*(1-s) + top*s, 1])[:3]
        pole = M[:3,:3] @ ((lat*sx*0.7 - up*1.0 + fwd*0.35)*(1-s) + (lat*sx*1.0 + fwd*0.2)*s)
        miss = max(miss, lift.reach(d, T[f], Q[f], side, target, pole))
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), M[:3,:3] @ (-lat*sx))
print('hands reach their spots within %.3f m' % miss)
bells = lift.dumbbells(d)
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, 20, 34), ([[0.9,1.3,2.8],[0,1.15,0]], [[2.8,1.3,0.6],[0,1.15,0]]), 'ohp.png', W=240, H=330)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
