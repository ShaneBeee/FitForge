"""Hinge group, from Mixamo's Overhead Squat (frame 0 standing tall; frame 127 hinged with a flat back, soft knees).
KIND = rdl (dumbbell Romanian deadlift: blends standing -> hinge -> standing with the feet planted; dumbbells hang
in front of his thighs, palms toward him, sliding down to his shins) | slrdl (single-leg RDL: standing on his left
leg, he tips forward from the left hip while the right leg lifts straight back in line with his body; dumbbell in
the right hand) | reversefly (held in the hinge; arms raised out wide from a hang to shoulder height, soft elbows)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, skin, set_world_rot, mq, qm
KIND = os.environ.get('KIND', 'rdl')
d, T0, Q0 = lift.load('/mnt/user-data/uploads/60e4a29f-Overhead_Squat.fbx')
I, par, world = d['I'], d['par'], d['world']
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
STAND, HINGE = 0, 127
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
def nlerp(Qa, Qb, t):
    Qb = np.where(((Qa*Qb).sum(1) < 0)[:,None], -Qb, Qb); q = Qa*(1-t) + Qb*t
    return q/np.linalg.norm(q, axis=1, keepdims=True)
NF = 80
def phase(f):            # 0 = standing, 1 = the bottom of the hinge / arms up
    if f < 12: return 0.0
    if f < 45: return smooth((f-12)/33)
    if f < 52: return 1.0
    if f < 75: return 1 - smooth((f-52)/23)
    return 0.0
down = np.array([0, -1.0, 0]); fwd = np.array([0, 0, 1.0]); lat = np.array([1.0, 0, 0])
la = np.linalg.norm(world[I['LeftForeArm']][:3,3]-world[I['LeftArm']][:3,3]); lb = np.linalg.norm(world[I['LeftHand']][:3,3]-world[I['LeftForeArm']][:3,3])
lu = np.linalg.norm(world[I['LeftLeg']][:3,3]-world[I['LeftUpLeg']][:3,3]); ll = np.linalg.norm(world[I['LeftFoot']][:3,3]-world[I['LeftLeg']][:3,3])
WH = fk(T0[HINGE], Q0[HINGE], par)
feet = {sd: (WH[I[sd+'Foot']][:3,3].copy(), WH[I[sd+'Foot']][:3,:3].copy(), WH[I[sd+'ToeBase']][:3,:3].copy()) for sd in ('Left', 'Right')}
def plant(Tf, Qf, sides=('Left', 'Right')):
    for sd in sides:
        p, Rf, Rt = feet[sd]; W = fk(Tf, Qf, par)
        pole = W[I[sd+'Leg']][:3,3] - (W[I[sd+'UpLeg']][:3,3] + W[I[sd+'Foot']][:3,3])/2 + fwd*0.05
        lift.leg(d, Tf, Qf, sd, p, pole)
        set_world_rot(Tf, Qf, par, I[sd+'Foot'], Rf); set_world_rot(Tf, Qf, par, I[sd+'ToeBase'], Rt)
# standing pose with the hinge frame's feet: frame 0's body over frame 127's foot placement
Ts, Qs = T0[STAND].copy(), Q0[STAND].copy()
Ts[0][[0, 2]] = (T0[HINGE][0][[0, 2]] + (fk(Ts, Qs, par)[0][:3,3] - fk(T0[HINGE], Q0[HINGE], par)[0][:3,3])[[0, 2]]*0)  # over the feet
mid_feet = (feet['Left'][0] + feet['Right'][0])/2; hs = fk(Ts, Qs, par)[0][:3,3]
Ts[0] = Ts[0] + np.array([mid_feet[0] - hs[0], 0, mid_feet[2] - 0.02 - hs[2]])
plant(Ts, Qs)

from glbmesh import load_glb
DBV = load_glb(lift.DBGLB)['V']; DBV = (DBV - DBV.mean(0))*(0.30/np.ptp(DBV[:,0]))
P0 = skin(Ts, Qs, par, world, d['V'], d['ji'], d['jw']); W0s = fk(Ts, Qs, par)
def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab)/np.dot(ab, ab), 0, 1); return np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
THIGH_R = {sd: np.percentile(seg_dist(P0[dom == sd+'UpLeg'], W0s[I[sd+'UpLeg']][:3,3], W0s[I[sd+'Leg']][:3,3]), 97) for sd in ('Left', 'Right')}
SHIN_R = {sd: np.percentile(seg_dist(P0[dom == sd+'Leg'], W0s[I[sd+'Leg']][:3,3], W0s[I[sd+'Foot']][:3,3]), 97) for sd in ('Left', 'Right')}
def hang_clear(Tf, Qf, side, target, pole, thumb, push_dir=None):
    """Reach for target; push the dumbbell off his thighs and shins (forward, or along push_dir) until clear."""
    for _ in range(5):
        lift.reach(d, Tf, Qf, side, target, pole)
        lift.orient_hand(d, Tf, Qf, side, lift.forearm(d, Tf, Qf, side), thumb)
        W = fk(Tf, Qf, par); h = I[side+'Hand']; _, a, cb = lift.grip_bind(d, side)
        tmp = np.array([0,0,1.0]) if abs(a[2]) < 0.9 else np.array([1.0,0,0]); u = unit(np.cross(a, tmp)); w = np.cross(a, u)
        Mh = W[h] @ np.linalg.inv(world[h]); Vw = (DBV[::3] @ np.c_[a, u, w].T + cb) @ Mh[:3,:3].T + Mh[:3,3]
        worst = 0
        for sd in ('Left', 'Right'):
            for A, B, r in ((W[I[sd+'UpLeg']][:3,3], W[I[sd+'Leg']][:3,3], THIGH_R[sd]), (W[I[sd+'Leg']][:3,3], W[I[sd+'Foot']][:3,3], SHIN_R[sd])):
                worst = max(worst, r + 0.012 - seg_dist(Vw, A, B).min())
        if worst <= 0: return
        target = target + (push_dir if push_dir is not None else fwd)*worst

T = np.zeros((NF,) + T0.shape[1:]); Q = np.zeros((NF,) + Q0.shape[1:])
bells_sides = ('Left', 'Right')
for f in range(NF):
    s = phase(f)
    if KIND == 'rdl':
        Q[f] = nlerp(Qs, Q0[HINGE], s); T[f] = Ts*(1-s) + T0[HINGE]*s
        plant(T[f], Q[f])
    elif KIND == 'reversefly':
        T[f], Q[f] = T0[HINGE].copy(), Q0[HINGE].copy()
    else:   # slrdl
        T[f], Q[f] = Ts.copy(), Qs.copy()
        W = fk(T[f], Q[f], par); pv = W[I['LeftUpLeg']][:3,3]
        R = rot(lat, float(os.environ.get('TIP', '72'))*s)               # tipping forward about the standing hip
        if (R @ (W[I['Head']][:3,3] - pv))[2] < (W[I['Head']][:3,3] - pv)[2]: R = rot(lat, -float(os.environ.get('TIP', '72'))*s)
        T[f][0] = pv + R @ (T[f][0] - pv); Q[f][0] = mq(R @ qm(Q[f][0]))
        plant(T[f], Q[f], ('Left',))
        W = fk(T[f], Q[f], par)
        body = unit(W[I['Neck']][:3,3] - W[I['Hips']][:3,3])
        hp = W[I['RightUpLeg']][:3,3]
        planted = feet['Right'][0] - hp                                   # where the right foot stands
        w = smooth(min(1.0, s*1.6))                                       # lifts off early in the tip, then follows his body line
        dirv = unit(planted*(1-w) + (-body)*np.linalg.norm(planted)*w)
        L = np.linalg.norm(planted)*(1-w) + (lu + ll)*0.985*w
        tgt = hp + dirv*L - down*0.04*np.sin(np.pi*w)              # a little clearance as the foot leaves the floor
        lift.leg(d, T[f], Q[f], 'Right', tgt, -down*0 + fwd*0.0 + down*1.0)
        Rshin = fk(T[f], Q[f], par)[I['RightLeg']][:3,:3] @ W0s[I['RightLeg']][:3,:3].T
        set_world_rot(T[f], Q[f], par, I['RightFoot'], Rshin @ W0s[I['RightFoot']][:3,:3])
        if w < 0.05:
            set_world_rot(T[f], Q[f], par, I['RightFoot'], feet['Right'][1]); set_world_rot(T[f], Q[f], par, I['RightToeBase'], feet['Right'][2])
    if KIND != 'slrdl': lift.fist(d, T[f], Q[f])
    else: lift.fist(d, T[f], Q[f], ('Right',))
    W = fk(T[f], Q[f], par)
    for side, sx in (('Left', 1), ('Right', -1)):
        S = W[I[side+'Arm']][:3,3]
        if KIND == 'rdl':
            hang_clear(T[f], Q[f], side, S + down*(la + lb)*0.95 + fwd*0.03 - lat*sx*0.03, -fwd + lat*sx*0.4, -lat*sx)
        elif KIND == 'slrdl':
            if side == 'Right':
                hang_clear(T[f], Q[f], side, S + down*(la + lb)*0.95 + fwd*0.02, -fwd + lat*sx*0.3, fwd, push_dir=lat*sx)
            else:
                lift.reach(d, T[f], Q[f], side, S + down*(la + lb)*0.93 + lat*sx*0.12 + fwd*0.05, -fwd + lat*sx*0.4)
        else:
            r = np.radians(float(os.environ.get('RAISE', '78'))*s)
            dirv = unit(down*np.cos(r) + unit(lat*sx + fwd*0.10)*np.sin(r))
            target = S + dirv*(la + lb)*0.93 + fwd*0.04*(1-s)
            lift.reach(d, T[f], Q[f], side, target, -down*0.6 - fwd*0.6 + lat*sx*0.2)
            lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), fwd)
bells = lift.dumbbells(d, sides=('Right',) if KIND == 'slrdl' else ('Left', 'Right')); props = []
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    k = int(np.argmax([phase(f) for f in range(NF)]))
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, k//2, k), ([[2.6,1.0,0.6],[0,0.75,0.1]], [[0.8,1.0,2.6],[0,0.75,0.1]]), 'hinge.png', W=220, H=280)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
