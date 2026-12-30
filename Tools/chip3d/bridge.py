"""Glute bridges on the floor, from the floor press set-up (press.py KIND=floor: Laying with knees bent, feet flat).
The hips lift by turning the pelvis about his upper back (Spine2) while his chest, head and arms stay on the floor;
the legs are re-reached each frame so the feet stay planted.
KIND = bridge (arms flat at his sides) | dbbridge (one dumbbell across his hips, held with both hands)
| slbridge (single-leg: right leg held straight, thigh in line with the left)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
MY_KIND = os.environ.get('KIND', 'bridge')
os.environ['KIND'] = 'floor'
src = open('/home/claude/fbx/press.py').read()
exec(src[:src.index("T = np.repeat(Tb[None], NF, 0)")])
KIND = MY_KIND; os.environ['KIND'] = KIND
import lift
from lift import unit, smooth
from adjust import fk, skin, set_world_rot, mq, qm
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
nrm = up; tofeet = feet_dir; tohead = -feet_dir
NF = 75
def phase(f):            # 0 = hips on the floor, 1 = bridged
    if f < 10: return 0.0
    if f < 30: return smooth((f-10)/20)
    if f < 42: return 1.0
    if f < 70: return 1 - smooth((f-42)/28)
    return 0.0
W0 = fk(Tb, Qb, par)
feet = {sd: (W0[I[sd+'Foot']][:3,3].copy(), W0[I[sd+'Foot']][:3,:3].copy(), W0[I[sd+'ToeBase']][:3,:3].copy()) for sd in ('Left', 'Right')}
pivot = W0[I['Spine2']][:3,3].copy(); R_sp2 = W0[I['Spine2']][:3,:3].copy()
LIFT_DEG = float(os.environ.get('LIFT_DEG', '24'))
la = np.linalg.norm(world[I['LeftForeArm']][:3,3]-world[I['LeftArm']][:3,3]); lb = np.linalg.norm(world[I['LeftHand']][:3,3]-world[I['LeftForeArm']][:3,3])
lu = np.linalg.norm(world[I['LeftLeg']][:3,3]-world[I['LeftUpLeg']][:3,3]); ll = np.linalg.norm(world[I['LeftFoot']][:3,3]-world[I['LeftLeg']][:3,3])
T = np.repeat(Tb[None], NF, 0); Q = np.repeat(Qb[None], NF, 0)
_dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
bells = []
if KIND == 'dbbridge':
    # one dumbbell lying across the front of his hips, pinned to the pelvis
    from glbmesh import load_glb
    G = load_glb(lift.DBGLB); sc = 0.30/np.ptp(G['V'][:,0]); Vc = (G['V'] - G['V'].mean(0))*sc
    P0 = skin(Tb, Qb, par, world, d['V'], d['ji'], d['jw']); hipj = W0[I['Hips']][:3,3]
    near = np.abs(P0[:,2] - (hipj[2] + float(os.environ.get('DB_Z', '-0.04')))) < 0.04
    trunk_only = ~np.array([('Hand' in n) or ('Arm' in n) or ('Shoulder' in n) for n in _dom])     # not his resting hands
    top_y = P0[near & (np.abs(P0[:,0]) < 0.15) & trunk_only][:,1].max()
    c0 = np.array([0, top_y + float(os.environ.get('DB_REST', '0.035')), hipj[2] + float(os.environ.get('DB_Z', '-0.04'))])
    Rr = np.c_[lat, nrm, np.cross(lat, nrm)]
    Vw = Vc @ Rr.T + c0; Nw = G['N'] @ Rr.T
    h = I['Hips']; toBind = world[h] @ np.linalg.inv(W0[h])
    DB_C_BIND = (toBind @ np.r_[c0, 1])[:3]
    bells = [dict(name='Dumbbell', V=(np.c_[Vw, np.ones(len(Vw))] @ toBind.T)[:,:3], pvi=G['pvi'], N=Nw @ toBind[:3,:3].T, UV=G['UV'], tex=G['tex'], texname='Dumbbell', joint=h)]
HANDV = {sd: np.array([n.startswith(sd+'Hand') for n in _dom]) for sd in ('Left', 'Right')}
# sign: turning about +lat by +deg must raise the hips
test = rot(lat, 10) @ (W0[I['Hips']][:3,3] - pivot)
SIGN = 1 if test[1] > (W0[I['Hips']][:3,3] - pivot)[1] else -1
for f in range(NF):
    s = phase(f)
    R = rot(lat, SIGN*LIFT_DEG*s)
    T[f][0] = pivot + R @ (Tb[0] - pivot); Q[f][0] = mq(R @ qm(Qb[0]))
    set_world_rot(T[f], Q[f], par, I['Spine2'], R_sp2)          # chest, head and arms stay down
    for sd, sx in (('Left', 1), ('Right', -1)):
        if KIND == 'slbridge' and sd == 'Right': continue
        p, Rf, Rt = feet[sd]
        W = fk(T[f], Q[f], par)
        lift.leg(d, T[f], Q[f], sd, p, nrm + tofeet*0.5 + lat*sx*0.1)
        set_world_rot(T[f], Q[f], par, I[sd+'Foot'], Rf); set_world_rot(T[f], Q[f], par, I[sd+'ToeBase'], Rt)
    if KIND == 'slbridge':
        # right leg straight, its thigh parallel to the planted left thigh, foot relaxed
        W = fk(T[f], Q[f], par)
        thigh = unit(W[I['LeftLeg']][:3,3] - W[I['LeftUpLeg']][:3,3])
        tgt = W[I['RightUpLeg']][:3,3] + thigh*(lu + ll)*0.985
        lift.leg(d, T[f], Q[f], 'Right', tgt, nrm + tofeet*0.2)
        Wf = fk(T[f], Q[f], par); Rshin = Wf[I['RightLeg']][:3,:3] @ W0[I['RightLeg']][:3,:3].T
        set_world_rot(T[f], Q[f], par, I['RightFoot'], rot(lat, 0) @ Rshin @ W0[I['RightFoot']][:3,:3])
    W = fk(T[f], Q[f], par)
    for sd, sx in (('Left', 1), ('Right', -1)):
        S = W[I[sd+'Arm']][:3,3]
        if KIND == 'dbbridge':
            H = W[I['Hips']]; c = (H @ np.linalg.inv(world[I['Hips']]) @ np.r_[DB_C_BIND, 1])[:3]
            tgt = c + lat*sx*0.05 + tohead*0.06 + nrm*0.04
            lift.reach(d, T[f], Q[f], sd, tgt, lat*sx*1.0 + nrm*0.2)
            lift.orient_hand(d, T[f], Q[f], sd, lift.forearm(d, T[f], Q[f], sd), -lat*sx)
        else:
            tgt = np.array([S[0] + sx*0.10, 0.035, S[2]]) + tofeet*(la + lb)*0.93
            for _ in range(3):        # hands resting on the floor, not in it
                lift.reach(d, T[f], Q[f], sd, tgt, -nrm*0.3 + lat*sx*1.0)
                lift.flat_hand(d, T[f], Q[f], sd, tofeet, -nrm)          # palm flat on the floor, fingers toward his feet
                Pq = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[HANDV[sd]]
                if Pq[:,1].min() > -0.003: break
                tgt = tgt + np.array([0, -Pq[:,1].min() + 0.004, 0])
props = []
if __name__ == '__main__':
    P = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); k = int(np.argmax([phase(f) for f in range(NF)]))
    Wt = fk(T[k], Q[k], par); Pt = skin(T[k], Q[k], par, world, d['V'], d['ji'], d['jw'])
    print('hips joint down %.3f, up %.3f; lowest body point down %.3f up %.3f' % (fk(T[0], Q[0], par)[I['Hips']][1,3], Wt[I['Hips']][1,3], P[:,1].min(), Pt[:,1].min()))
    if bells: lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, k), ([[2.4,0.7,0.2],[0,0.25,0]], [[1.2,1.2,1.6],[0,0.25,0]]), 'bridge.png', W=280, H=200)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
