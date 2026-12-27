"""Supported one-arm dumbbell row. Body: the bent-over row's hinge (Overhead Squat, frame 127), his left hand
flat on a bench set crosswise in front of him; the right arm rows one dumbbell from a hang to the hip."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk
d, T0, Q0 = lift.load('/mnt/user-data/uploads/60e4a29f-Overhead_Squat.fbx')
I, par, world = d['I'], d['par'], d['world']
BASE = 127; NF = 75
def phase(f):
    if f < 10: return 0.0
    if f < 32: return smooth((f-10)/22)
    if f < 40: return 1.0
    if f < 70: return 1 - smooth((f-40)/30)
    return 0.0
T = np.repeat(T0[BASE:BASE+1], NF, 0); Q = np.repeat(Q0[BASE:BASE+1], NF, 0)
W = fk(T[0], Q[0], par); hip = W[I['Hips']][:3,3]; neck = W[I['Neck']][:3,3]
up = np.array([0, 1.0, 0]); down = np.array([0, -1.0, 0]); fwd = np.array([0, 0, 1.0]); lat = np.array([1.0, 0, 0])
def arm_len(side):
    return (np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3]),
            np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3]))
# support hand: in front of his left shoulder, a little in, arm nearly straight
SL = W[I['LeftArm']][:3,3]; la, lb = arm_len('Left')
PLANT_FWD = float(os.environ.get('PLANT_FWD', '0.22')); PLANT_IN = float(os.environ.get('PLANT_IN', '0.02'))
drop = np.sqrt(max(((la+lb)*0.95)**2 - PLANT_FWD**2, 0))
plant = SL + fwd*PLANT_FWD - lat*PLANT_IN + down*drop
PAD_TOP = plant[1] - 0.037
THUMB_OUT = float(os.environ.get('THUMB_OUT', '0.6'))
SPREAD = {'Thumb': 0, 'Index': 9, 'Middle': 2, 'Ring': -5, 'Pinky': -12}
def flat_hand(Tf, Qf, side='Left'):
    """Fingers straight and spread a little, as when the palm presses flat on the pad."""
    from adjust import set_world_rot
    h = I[side+'Hand']; Wh = fk(Tf, Qf, par)[h][:3,:3]; Rh = Wh @ world[h][:3,:3].T
    def rot(axis, deg):
        ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
        return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
    from adjust import fromto
    # level the palm: roll the hand about its long axis until the knuckle line is horizontal
    W_ = fk(Tf, Qf, par); L = unit(W_[I[side+'HandMiddle1']][:3,3] - W_[h][:3,3])
    v = W_[I[side+'HandIndex1']][:3,3] - W_[I[side+'HandPinky1']][:3,3]; v = unit(v - np.dot(v, L)*L)
    t = unit(np.cross(L, up)); t = t if np.dot(t, v) > 0 else -t
    ang = np.degrees(np.arctan2(np.dot(np.cross(v, t), L), np.dot(v, t)))
    set_world_rot(Tf, Qf, par, h, rot(L, ang) @ fk(Tf, Qf, par)[h][:3,:3])
    Wh = fk(Tf, Qf, par)[h][:3,:3]; Rh = Wh @ world[h][:3,:3].T; W_ = fk(Tf, Qf, par)
    normal = unit(np.cross(W_[I[side+'HandMiddle1']][:3,3] - W_[h][:3,3], W_[I[side+'HandIndex1']][:3,3] - W_[I[side+'HandPinky1']][:3,3]))
    for fn, deg in SPREAD.items():
        if fn == 'Thumb': continue
        for k in (1, 2, 3):
            n = side+'Hand%s%d' % (fn, k)
            if n not in I: continue
            set_world_rot(Tf, Qf, par, I[n], rot(normal, deg) @ Rh @ world[I[n]][:3,:3])
    # thumb: out to the side along the pad, toward his other hand and a little forward
    W_ = fk(Tf, Qf, par); L = unit(W_[I[side+'HandMiddle1']][:3,3] - W_[h][:3,3])
    side_in = unit(W_[I[side+'HandIndex1']][:3,3] - W_[I[side+'HandPinky1']][:3,3])
    tdir = unit(side_in*THUMB_OUT + L*(1-THUMB_OUT) + up*0.10)
    for k in (1, 2, 3):
        j = I[side+'HandThumb%d' % k]; c = I.get(side+'HandThumb%d' % (k+1))
        if c is None: continue
        Wq = fk(Tf, Qf, par); cur = Wq[c][:3,3] - Wq[j][:3,3]
        set_world_rot(Tf, Qf, par, j, fromto(cur, tdir) @ Wq[j][:3,:3])
TOP_ALONG, TOP_DOWN, TOP_OUT, ARC_OUT, ARC_FWD = 0.50, 0.04, 0.10, 0.08, 0.06
for f in range(NF):
    lift.fist(d, T[f], Q[f], ('Right',)); s = phase(f)
    lift.reach(d, T[f], Q[f], 'Left', plant, np.array([0.5, 0.2, -1.0]))
    lift.orient_hand(d, T[f], Q[f], 'Left', unit(fwd*1.0 + down*0.03 - lat*0.1), -lat)   # flat, fingers forward
    flat_hand(T[f], Q[f])
    S = fk(T[f], Q[f], par)[I['RightArm']][:3,3]; la, lb = arm_len('Right')
    bottom = S + down*(la+lb)*0.96 + fwd*0.03
    line = neck + (hip-neck)*TOP_ALONG
    top = np.array([S[0] - TOP_OUT, line[1], line[2]]) + down*TOP_DOWN
    arc = np.sin(np.pi*s)
    target = bottom*(1-s) + top*s + np.array([-ARC_OUT, 0, ARC_FWD])*arc
    lift.reach(d, T[f], Q[f], 'Right', target, np.array([-0.25, 1.0, -0.6]))
    lift.orient_hand(d, T[f], Q[f], 'Right', lift.forearm(d, T[f], Q[f], 'Right'), fwd)
bells = lift.dumbbells(d, sides=('Right',))
W = fk(T[0], Q[0], par)
props = [lift.bench(PAD_TOP, SL[0]-0.22, SL[0]+0.68, across=True, z=plant[2]+0.02)]
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    Wp = fk(T[0], Q[0], par)
    print('support wrist at %.3f, pad top %.3f; pad z %.2f..%.2f, x %.2f..%.2f' % (Wp[I['LeftHand']][1,3], PAD_TOP, props[0]['V'][:,2].min(), props[0]['V'][:,2].max(), props[0]['V'][:,0].min(), props[0]['V'][:,0].max()))
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells + props, (0, 20, 36), ([[2.6,1.1,1.2],[0,0.65,0.2]], [[-1.4,1.2,2.4],[0,0.65,0.2]]), 'onearm.png')
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', NF, 'frames')
