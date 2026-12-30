"""Standing calf raise, on Mixamo's Idle (breathing, small sway; three reps per loop).
He rises onto the balls of his feet: each foot pivots about its ball (ToeBase joint), toes stay flat on the floor,
hips rise by as much as the ankles, legs re-reached each frame. MODE=bw (arms relaxed as in the idle) or db
(dumbbells hanging at his sides, kept clear of his thighs)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, set_world_rot
MODE = os.environ.get('MODE', 'bw')
d, T, Q = lift.load('/mnt/user-data/uploads/07d8912a-Idle.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); REP = NF/3; T = T.copy(); Q = Q.copy()
def phase(f):
    g = (f % REP) * 90/REP
    if g < 10: return 0.0
    if g < 30: return smooth((g-10)/20)
    if g < 42: return 1.0
    if g < 72: return 1 - smooth((g-42)/30)
    return 0.0
RISE = float(os.environ.get('RISE', '40'))      # degrees the foot tips up about its ball at the top
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
PARALLEL = os.environ.get('PARALLEL', '1') == '1'
for f in range(NF):
    s = phase(f)
    if PARALLEL:
        # feet parallel, toes straight ahead (the idle stands with them turned out): each foot turned about its ankle
        W = fk(T[f], Q[f], par)
        lat = unit(W[I['LeftUpLeg']][:3,3] - W[I['RightUpLeg']][:3,3]); lat[1] = 0; lat = unit(lat)
        fwd = np.cross(lat, [0, 1.0, 0])
        for side in ('Left', 'Right'):
            ankle = W[I[side+'Foot']][:3,3]; toe = W[I[side+'ToeBase']][:3,3]
            v = toe - ankle; v[1] = 0; v = unit(v)
            yaw = np.degrees(np.arctan2(np.dot(np.cross(v, fwd), [0, 1.0, 0]), np.dot(v, fwd)))
            Rf = rot([0, 1.0, 0], yaw) @ W[I[side+'Foot']][:3,:3]; Rt = rot([0, 1.0, 0], yaw) @ W[I[side+'ToeBase']][:3,:3]
            pole = fwd + np.array([0, 0.0, 0])
            lift.leg(d, T[f], Q[f], side, ankle, pole)
            set_world_rot(T[f], Q[f], par, I[side+'Foot'], Rf)
            set_world_rot(T[f], Q[f], par, I[side+'ToeBase'], Rt)
            W = fk(T[f], Q[f], par)
    W = fk(T[f], Q[f], par)
    feet = {}
    for side in ('Left', 'Right'):
        a, b = W[I[side+'Foot']], W[I[side+'ToeBase']]
        ankle, ball = a[:3,3], b[:3,3]
        axis = unit(W[I['LeftUpLeg']][:3,3] - W[I['RightUpLeg']][:3,3]); axis[1] = 0; axis = unit(axis)
        R = rot(axis, RISE*s)                                     # heel up, about the ball
        new_ankle = ball + R @ (ankle - ball)
        feet[side] = (new_ankle, R @ a[:3,:3], b[:3,:3].copy())
        if (R @ (ankle - ball))[1] < (ankle - ball)[1]: raise SystemExit('rotation sign is wrong')
    lift_y = np.mean([feet[sd][0][1] - W[I[sd+'Foot']][1,3] for sd in feet])
    T[f][0] = T[f][0] + np.array([0, lift_y, 0])
    for side, (p, Rf, Rt) in feet.items():
        Wq = fk(T[f], Q[f], par)
        pole = Wq[I[side+'Leg']][:3,3] - (Wq[I[side+'UpLeg']][:3,3] + Wq[I[side+'Foot']][:3,3])/2 + np.array([0, 0, 0.05])
        if PARALLEL: pole = np.cross(unit(Wq[I['LeftUpLeg']][:3,3] - Wq[I['RightUpLeg']][:3,3]), [0, 1.0, 0]) + np.array([0, 0.0, 0])
        lift.leg(d, T[f], Q[f], side, p, pole)
        set_world_rot(T[f], Q[f], par, I[side+'Foot'], Rf)
        set_world_rot(T[f], Q[f], par, I[side+'ToeBase'], Rt)    # toes stay flat on the floor
bells = []
if MODE == 'db':
    sp = I['Spine2']
    for f in range(NF):
        lift.fist(d, T[f], Q[f]); W = fk(T[f], Q[f], par)
        R0 = W[sp][:3,:3] @ world[sp][:3,:3].T; up, fwd, lat = R0 @ [0,1.0,0], R0 @ [0,0,1.0], R0 @ [1.0,0,0]
        for side, sx in (('Left', 1), ('Right', -1)):
            S = W[I[side+'Arm']][:3,3]
            la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3]); lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
            target = S - up*(la+lb)*0.95 + lat*sx*0.10 + fwd*0.02
            for _ in range(4):
                lift.reach(d, T[f], Q[f], side, target, -fwd + lat*sx*0.3)
                lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), fwd)
                Wq = fk(T[f], Q[f], par); A, B = Wq[I[side+'UpLeg']][:3,3], Wq[I[side+'Leg']][:3,3]
                hp = Wq[I[side+'Hand']][:3,3]; ab = B - A; t = np.clip(np.dot(hp - A, ab)/np.dot(ab, ab), 0, 1)
                away = hp - (A + t*ab); away[1] = 0; gap = np.linalg.norm(away)
                if gap > 0.20: break
                target = target + unit(away)*(0.20 - gap + 0.005)
    bells = lift.dumbbells(d)
if __name__ == '__main__':
    from adjust import skin
    lows = [skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[:,1].min() for f in (0, int(REP*0.4))]
    W = fk(T[int(REP*0.4)], Q[int(REP*0.4)], par)
    print('lowest body point standing %.3f, up on toes %.3f; heel lift %.3f m' % (lows[0], lows[1], W[I['LeftFoot']][1,3] - fk(T[0], Q[0], par)[I['LeftFoot']][1,3]))
    if bells: lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, int(REP*0.4)), ([[0.9,1.0,2.7],[0,0.85,0]], [[2.7,0.6,0.4],[0,0.5,0]]), 'calf.png', W=240, H=320)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
