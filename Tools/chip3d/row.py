"""Bent-over dumbbell row. Body: Mixamo's Overhead Squat held at the moment he is hinged over with a flat back
(about 30 degrees above horizontal, knees soft). Arms: rowed by hand from a straight hang to the hip, neutral grip."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk
d, T0, Q0 = lift.load('/mnt/user-data/uploads/60e4a29f-Overhead_Squat.fbx')
I, par = d['I'], d['par']
BASE = int(os.environ.get('BASE', '127'))
NF = 75
def phase(f):          # 0 = arms hanging, 1 = dumbbells at the hips
    if f < 10: return 0.0
    if f < 32: return smooth((f-10)/22)
    if f < 40: return 1.0
    if f < 70: return 1 - smooth((f-40)/30)
    return 0.0
T = np.repeat(T0[BASE:BASE+1], NF, 0); Q = np.repeat(Q0[BASE:BASE+1], NF, 0)
W = fk(T[0], Q[0], par)
hip = W[I['Hips']][:3,3]; neck = W[I['Neck']][:3,3]
down = np.array([0, -1.0, 0]); fwd = np.array([0, 0, 1.0])
TOP_ALONG = float(os.environ.get('TOP_ALONG', '0.50')); TOP_DOWN = float(os.environ.get('TOP_DOWN', '0.04')); TOP_OUT = float(os.environ.get('TOP_OUT', '0.10'))
ARC_OUT = float(os.environ.get('ARC_OUT', '0.08')); ARC_DOWN = float(os.environ.get('ARC_DOWN', '0.0')); ARC_FWD = float(os.environ.get('ARC_FWD', '0.06'))
miss = 0
for f in range(NF):
    lift.fist(d, T[f], Q[f]); s = phase(f)
    for side, sx in (('Left', 1), ('Right', -1)):
        S = fk(T[f], Q[f], par)[I[side+'Arm']][:3,3]
        la = np.linalg.norm(d['world'][I[side+'ForeArm']][:3,3]-d['world'][I[side+'Arm']][:3,3])
        lb = np.linalg.norm(d['world'][I[side+'Hand']][:3,3]-d['world'][I[side+'ForeArm']][:3,3])
        bottom = S + down*(la+lb)*0.96 + fwd*0.03
        line = neck + (hip-neck)*TOP_ALONG                       # along his back toward the hips
        top = np.array([S[0] + sx*TOP_OUT, line[1], line[2]]) + down*TOP_DOWN
        arc = np.sin(np.pi*s)
        target = bottom*(1-s) + top*s + np.array([sx*ARC_OUT, -ARC_DOWN, ARC_FWD])*arc
        pole = np.array([sx*0.25, 1.0, -0.6])                    # elbows travel up and back
        miss = max(miss, lift.reach(d, T[f], Q[f], side, target, pole))
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), fwd)
print('hands reach their spots within %.3f m' % miss)
bells = lift.dumbbells(d)
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, 20, 36), ([[2.6,1.0,1.0],[0,0.7,0.1]], [[0.9,0.9,2.6],[0,0.7,0.1]]), 'row.png')
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
