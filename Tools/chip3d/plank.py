"""Forearm plank from Mixamo's Plank (a high plank on straight arms, breathing).
Each frame the whole body tips down about his toes until his shoulders sit an upper arm's length above the
floor; then each arm is re-reached so the elbow rests on the floor under the shoulder with the forearm flat
on the floor pointing forward, hands in loose fists, thumbs up."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit
from adjust import fk, skin, mq, qm
d, T, Q = lift.load('/mnt/user-data/uploads/2cb2fe99-Plank.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); T = T.copy(); Q = Q.copy()
la = np.linalg.norm(world[I['LeftForeArm']][:3,3]-world[I['LeftArm']][:3,3])
lb = np.linalg.norm(world[I['LeftHand']][:3,3]-world[I['LeftForeArm']][:3,3])
ELBOW_Y = float(os.environ.get('ELBOW_Y', '0.085'))
def rot(axis, a):
    ax = unit(axis); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
FEET = float(os.environ.get('FEET', '0'))           # decline plank: raise his toes this high before tipping (0.427 lands them on the 0.40 seat)
if FEET:
    P0 = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    dom0 = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
    toe_low = P0[np.char.startswith(dom0.astype(str), ('LeftToe')) | np.char.startswith(dom0.astype(str), 'RightToe')][:,1].min()
    for f in range(NF): T[f][0] = T[f][0] + np.array([0, FEET - toe_low, 0])
for f in range(NF):
    W = fk(T[f], Q[f], par)
    toe = (W[I['LeftToeBase']][:3,3] + W[I['RightToeBase']][:3,3])/2
    Sm = (W[I['LeftArm']][:3,3] + W[I['RightArm']][:3,3])/2
    lat = unit(W[I['LeftArm']][:3,3] - W[I['RightArm']][:3,3]); lat[1] = 0; lat = unit(lat)
    v = Sm - toe; horiz = np.linalg.norm([v[0], v[2]]); cur = np.arctan2(v[1], horiz)
    want = np.arcsin(np.clip((la*0.97 + ELBOW_Y - toe[1]) / np.linalg.norm(v), -1, 1))
    fwd_h = unit(np.array([v[0], 0, v[2]]))
    axis = np.cross(fwd_h, [0, 1.0, 0])                 # turning about it by +a raises the head end
    R = rot(axis, -(cur - want))
    T[f][0] = toe + R @ (T[f][0] - toe); Q[f][0] = mq(R @ qm(Q[f][0]))
    lift.fist(d, T[f], Q[f])
    W = fk(T[f], Q[f], par)
    fwd = unit(np.array([W[I['Head']][0,3] - toe[0], 0, W[I['Head']][2,3] - toe[2]]))
    for side in ('Left', 'Right'):
        S = W[I[side+'Arm']][:3,3]; sx = np.sign(np.dot(S - Sm, lat))
        E = np.array([S[0], ELBOW_Y, S[2]]) + fwd*0.02
        Wr = E + fwd*lb*0.99 - lat*sx*0.06 + np.array([0, 0.005, 0])
        lift.reach(d, T[f], Q[f], side, Wr, unit(E - S) + fwd*0.0)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), np.array([0, 1.0, 0]))
bells = []; props = []
if FEET:
    # the chair under his toes, its front facing his head, toes resting just in from the seat edge
    P = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    dom0 = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
    tv = P[np.char.startswith(dom0.astype(str), 'LeftToe') | np.char.startswith(dom0.astype(str), 'RightToe') | np.char.startswith(dom0.astype(str), 'LeftFoot') | np.char.startswith(dom0.astype(str), 'RightFoot')]
    props = [lift.chair(z=tv[tv[:,1] < lift.CHAIR_SEAT + 0.03][:,2].max() + 0.03, yaw=0)]
if __name__ == '__main__':
    W = fk(T[0], Q[0], par)
    P = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
    for part in ('LeftForeArm', 'LeftHand', 'LeftToeBase', 'Hips', 'Spine2', 'Head'):
        print(part, 'lowest %.3f' % P[dom == part][:,1].min())
    print('elbow', W[I['LeftForeArm']][:3,3].round(3), 'shoulder', W[I['LeftArm']][:3,3].round(3))
    if os.environ.get('VIEW'): lift.view(d, T, Q, props, (0, NF//2), ([[2.6,0.7,0.5],[0,0.25,0]], [[1.2,0.9,2.2],[0,0.25,0]]), 'plank.png', W=300, H=220)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, props); print('written', NF, 'frames')
