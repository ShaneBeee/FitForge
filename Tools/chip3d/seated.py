"""Seated dumbbell shoulder press. Body: Mixamo's Male Sitting Pose with his spine, neck and head stood up
straight against an upright padded backrest (boxes); arms pressed like the standing overhead press."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, skin, set_world_rot
d, T0, Q0 = lift.load('/mnt/user-data/uploads/46782f1b-Male_Sitting_Pose.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = 90
def phase(f):
    if f < 8: return 0.0
    if f < 30: return smooth((f-8)/22)
    if f < 40: return 1.0
    if f < 75: return 1 - smooth((f-40)/35)
    return 0.0
Tb, Qb = T0[0].copy(), Q0[0].copy()
up = np.array([0, 1.0, 0]); fwd = np.array([0, 0, 1.0]); lat = np.array([1.0, 0, 0])
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
for n, k in (('Spine', 0.0), ('Spine1', 0.0), ('Spine2', 0.0), ('Neck', 0.0), ('Head', 0.0)):
    set_world_rot(Tb, Qb, par, I[n], rot(lat, float(os.environ.get('LEAN', '-4'))) @ world[I[n]][:3,:3])
lift.fist(d, Tb, Qb)
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
T = np.repeat(Tb[None], NF, 0); Q = np.repeat(Qb[None], NF, 0)
W0 = fk(Tb, Qb, par)
spots = {}
for side, sx in (('Left', 1), ('Right', -1)):
    S = W0[I[side+'Arm']][:3,3]
    la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3])
    lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
    spots[side] = (S + up*0.06 + lat*sx*0.13 + fwd*0.08, S + up*(la+lb)*0.95 + lat*sx*0.10 + fwd*0.06, sx)
for f in range(NF):
    s = phase(f)
    for side, (bot, top, sx) in spots.items():
        pole = (lat*sx*0.7 - up*1.0 + fwd*0.35)*(1-s) + (lat*sx*1.0 + fwd*0.2)*s
        lift.reach(d, T[f], Q[f], side, bot*(1-s) + top*s, pole)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), -lat*sx)
bells = lift.dumbbells(d)
# seat and backrest
P = skin(Tb, Qb, par, world, d['V'], d['ji'], d['jw'])
hip = W0[I['Hips']][:3,3]
butt = np.isin(dom, ['Hips', 'LeftUpLeg', 'RightUpLeg']) & (P[:,2] < hip[2] + 0.12)
seat_top = P[butt][:,1].min()
backv = np.isin(dom, ['Hips', 'Spine', 'Spine1', 'Spine2']) & (P[:,1] > seat_top + 0.08)
back_z = P[backv][:,2].min()
PADC = (0.09, 0.09, 0.10); STEEL = (0.35, 0.37, 0.40); th = 0.07
props = [lift.box('SeatPad', np.array([0, seat_top - th/2, hip[2] + 0.10]), (0.32, th, 0.36), np.eye(3), PADC),
         lift.box('BackPad', np.array([0, seat_top + 0.36, back_z - th/2]), (0.30, 0.62, th), np.eye(3), PADC),
         lift.box('SeatPost', np.array([0, (seat_top - th)/2, hip[2] + 0.10]), (0.06, seat_top - th, 0.06), np.eye(3), STEEL, 0.35, 1),
         lift.box('BackPost', np.array([0, (seat_top + 0.3)/2, back_z - th - 0.03]), (0.06, seat_top + 0.3, 0.06), np.eye(3), STEEL, 0.35, 1),
         lift.box('Base', np.array([0, 0.02, hip[2] - 0.02]), (0.10, 0.04, 0.75), np.eye(3), STEEL, 0.35, 1)]
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    print('seat top %.3f, back pad front %.3f' % (seat_top, back_z))
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells + props, (0, 20, 34), ([[0.9,1.2,2.7],[0,0.95,0]], [[2.7,1.2,0.6],[0,0.95,0]]), 'seated.png', W=240, H=330)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', NF, 'frames')
