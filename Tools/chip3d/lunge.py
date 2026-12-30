"""Reverse lunge and split squat from Mixamo's Kneel (he steps his left foot back and lowers to the knee).
Reverse lunge: the step back and down, then back up (the long kneel in the middle is cut).
Split squat: the bottom stance held with both feet planted, hips rising and lowering (legs re-reached each frame).
Arms hang at his sides, with or without dumbbells (MODE=bw or db)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, qm, mq, set_world_rot
d, T0, Q0 = lift.load('/mnt/user-data/uploads/0783b690-Kneel.fbx')
I, par, world = d['I'], d['par'], d['world']
MODE = os.environ.get('MODE', 'db'); KIND = os.environ.get('KIND', 'lunge'); props = []

def nlerp(Qa, Qb, t):
    Qb = np.where(((Qa*Qb).sum(1) < 0)[:,None], -Qb, Qb); q = Qa*(1-t) + Qb*t
    return q/np.linalg.norm(q, axis=1, keepdims=True)
def blend(fa, fb, t):
    return T0[fa]*(1-t) + T0[fb]*t, nlerp(Q0[fa], Q0[fb], t)

if KIND == 'lunge':
    seq = [(f, None, 0) for f in range(38, 96)]                                    # step back and down
    seq += [(95, 190, smooth(k/8)) for k in range(1, 8)]                           # settle at the bottom
    seq += [(f, None, 0) for f in range(190, 236)]                                 # drive back up
    seq += [(235, 38, smooth(k/12)) for k in range(1, 12)]                         # back to the start stance
    T = []; Q = []
    for fa, fb, t in seq:
        if fb is None: T.append(T0[fa].copy()); Q.append(Q0[fa].copy())
        else: Tb, Qb = blend(fa, fb, t); T.append(Tb); Q.append(Qb)
    T = np.array(T); Q = np.array(Q)
else:
    B = 100; NF = 70
    def phase(f):          # 0 = bottom, 1 = top of the split squat
        if f < 6: return 0.0
        if f < 30: return smooth((f-6)/24)
        if f < 36: return 1.0
        if f < 64: return 1 - smooth((f-36)/28)
        return 0.0
    Wb = fk(T0[B], Q0[B], par)
    feet = {s: (Wb[I[s+'Foot']][:3,3].copy(), Wb[I[s+'Foot']][:3,:3].copy()) for s in ('Left', 'Right')}
    RISE = float(os.environ.get('RISE', '0.26')); shift = np.zeros(3)
    if KIND == 'bulgarian':          # rear foot laces-down on the bench behind him
        BENCH_Y = 0.44; pr = feet['Right'][0]
        shift = np.array([0, float(os.environ.get('LIFT', '0.0')), (pr[2] - float(os.environ.get('HIP_BACK', '0.30'))) - Wb[I['Hips']][2,3]])
        # foot turned so the toes point back along the pad (slightly down) with the laces on it, sole up
        a = np.radians(float(os.environ.get('FLIP', '150'))); Rx = np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
        Rfoot_t = Rx @ world[I['LeftFoot']][:3,:3]    # the standing foot flipped over: sole up, laces down, toes back
        rear = np.array([Wb[I['LeftUpLeg']][0,3], BENCH_Y + float(os.environ.get('ANKLE_UP', '0.062')), pr[2] - float(os.environ.get('REAR', '0.72'))])
        feet['Left'] = (rear, Rfoot_t)
        props = [lift.bench(BENCH_Y, rear[2] - 0.95, rear[2] + 0.10, x=rear[0]*0.5)]
    T = np.repeat(T0[B:B+1], NF, 0); Q = np.repeat(Q0[B:B+1], NF, 0)
    for f in range(NF):
        s = phase(f); T[f][0] = T0[B][0] + shift + np.array([0, RISE*s, 0.03*s])
        for side, pole in (('Left', np.array([0, -0.6, 1.0])), ('Right', np.array([0, 0.3, 1.0]))):
            p, R = feet[side]
            lift.leg(d, T[f], Q[f], side, p, pole)
            set_world_rot(T[f], Q[f], par, I[side+'Foot'], R)
            if KIND == 'bulgarian' and side == 'Left':
                # toes straight in line with the foot (the kneel had them bent up), so the shoe lies flat on the pad
                Rfoot = fk(T[f], Q[f], par)[I['LeftFoot']][:3,:3]
                set_world_rot(T[f], Q[f], par, I['LeftToeBase'], Rfoot @ world[I['LeftFoot']][:3,:3].T @ world[I['LeftToeBase']][:3,:3])
    for f in range(1, len(Q)):
        fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1

UPR = float(os.environ.get('UPR', '1.0'))
LEAN = float(os.environ.get('LEAN', '6'))
SH = [I['LeftShoulder'], I['RightShoulder']]
_di, _ti, _qi = lift.load('/mnt/user-data/uploads/07d8912a-Idle.fbx')
SH_IDLE = [_di['I']['LeftShoulder'], _di['I']['RightShoulder']]
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
for f in range(len(T)):          # tall chest and eyes forward: spine, neck and head stood up straight over the hips, facing where his hips face
    W = fk(T[f], Q[f], par)
    lat = W[I['LeftUpLeg']][:3,3] - W[I['RightUpLeg']][:3,3]; lat[1] = 0; lat = unit(lat)
    Ry = lift.frame(np.cross(lat, [0, 1.0, 0]), [0, 1.0, 0]) @ lift.frame([0, 0, 1.0], [0, 1.0, 0]).T
    for n, k in (('Spine', 0.4), ('Spine1', 0.7), ('Spine2', 1.0), ('Neck', 0.6), ('Head', 0.0)):
        set_world_rot(T[f], Q[f], par, I[n], rot(lat, LEAN*k) @ Ry @ world[I[n]][:3,:3])
    Q[f][SH] = _qi[0][SH_IDLE]
OUT = float(os.environ.get('OUT', '0.14')); REACH = float(os.environ.get('REACH', '0.98'))
# keep the back shoe's toe on top of the floor: bend the toe joint up where the recording pushes it under
from adjust import skin as _skin
_toe = I['LeftToeBase']; _sel = np.isin(d['ji'][:,0], [_toe] + [j for j in range(len(par)) if par[j] == _toe])
def _low(f): return _skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[_sel][:,1].min()
for f in range(len(T)):
    if _low(f) >= -0.002: continue
    W = fk(T[f], Q[f], par); ax = unit(W[I['LeftFoot']][:3,:3] @ (world[I['LeftFoot']][:3,:3].T @ [1.0, 0, 0]))
    R0 = W[_toe][:3,:3].copy(); best = None
    for deg in range(-50, 51, 5):
        set_world_rot(T[f], Q[f], par, _toe, rot(ax, deg) @ R0); lo = _low(f)
        if lo >= -0.002 and (best is None or abs(deg) < abs(best)): best = deg
    set_world_rot(T[f], Q[f], par, _toe, rot(ax, best if best is not None else 0) @ R0)
    lo = _low(f)
    if lo < -0.002:      # still under: lift the whole back foot by what is left, re-reaching the leg
        W = fk(T[f], Q[f], par); Rf = W[I['LeftFoot']][:3,:3].copy()
        pole = W[I['LeftLeg']][:3,3] - (W[I['LeftUpLeg']][:3,3] + W[I['LeftFoot']][:3,3])/2
        lift.leg(d, T[f], Q[f], 'Left', W[I['LeftFoot']][:3,3] + np.array([0, -lo + 0.002, 0]), pole)
        set_world_rot(T[f], Q[f], par, I['LeftFoot'], Rf)
down = np.array([0, -1.0, 0]); fwd = np.array([0, 0, 1.0])
for f in range(len(T)):
    if MODE == 'db': lift.fist(d, T[f], Q[f])
    W = fk(T[f], Q[f], par)
    lat = W[I['LeftUpLeg']][:3,3] - W[I['RightUpLeg']][:3,3]; lat[1] = 0; lat = unit(lat)
    fwd = np.cross(lat, [0, 1.0, 0])
    for side, sx in (('Left', 1), ('Right', -1)):
        S = W[I[side+'Arm']][:3,3]
        la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3])
        lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
        target = S + down*(la+lb)*REACH + lat*sx*OUT + fwd*0.01
        lift.reach(d, T[f], Q[f], side, target, lat*sx*0.3 - fwd)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), fwd - lat*sx*0.15)
bells = lift.dumbbells(d) if MODE == 'db' else []
if __name__ == '__main__':
    print(KIND, MODE, len(T), 'frames')
    if props: print('rear foot target', feet['Left'][0].round(2), 'reached', fk(T[0], Q[0], par)[I['LeftFoot']][:3,3].round(2))
    if bells: lift.check(d, T, Q, bells)
    else: lift.check(d, T, Q, [], stride=4)
    if os.environ.get('LOW'):
        from adjust import skin
        dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
        for f in range(0, len(T), 6):
            P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw']); k = P[:,1].argmin(); print(f, '%.3f' % P[k,1], dom[k])
    if os.environ.get('VIEW'):
        n = len(T); lift.view(d, T, Q, bells + props, (0, n//4, n//2, 3*n//4), ([[2.8,1.0,0.4],[0,0.6,-0.15]], [[1.2,1.0,2.6],[0,0.6,-0.15]]), 'lunge.png', W=200, H=280)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', len(T), 'frames')
