"""Dumbbell presses lying on his back, from Mixamo's Laying (held still), with knees bent and feet flat.
KIND=floor: dumbbell floor press, elbows come down to touch the floor.
KIND=bench: flat dumbbell bench press on the Meshy flat bench, elbows dip below the bench line."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, skin, set_world_rot, mq, qm
d, T0, Q0 = lift.load('/mnt/user-data/uploads/c1f74995-Laying.fbx')
I, par, world = d['I'], d['par'], d['world']
KIND = os.environ.get('KIND', 'floor')
NF = 75
def phase(f):          # 0 = dumbbells down at the chest, 1 = arms locked out
    if f < 8: return 0.0
    if f < 30: return smooth((f-8)/22)
    if f < 38: return 1.0
    if f < 68: return 1 - smooth((f-38)/30)
    return 0.0
BENCH_Y = float(os.environ.get('BENCH_Y', '0.44'))
up = np.array([0, 1.0, 0]); feet_dir = np.array([0, 0, 1.0]); lat = np.array([1.0, 0, 0])

Tb, Qb = T0[0].copy(), Q0[0].copy()
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
back = np.isin(dom, ['Hips', 'Spine', 'Spine1', 'Spine2', 'Head'])
if KIND == 'bench':
    # the Laying pose arches his back; on a bench he lies flat, so the spine is straightened in line with his hips
    from adjust import set_world_rot as _swr
    for n in ('Spine', 'Spine1', 'Spine2'):
        Wq = fk(Tb, Qb, par); Rh = Wq[I['Hips']][:3,:3] @ world[I['Hips']][:3,:3].T
        _swr(Tb, Qb, par, I[n], Rh @ world[I[n]][:3,:3])
if KIND == 'bench':
    # neck and head straight on from his chest, then tip his upper body down until his shoulder blades are as low
    # as his hips, so his whole back rests on the pad
    for n in ('Neck', 'Head'):
        Wq = fk(Tb, Qb, par); Rc = Wq[I['Spine2']][:3,:3] @ world[I['Spine2']][:3,:3].T
        _swr(Tb, Qb, par, I[n], Rc @ world[I[n]][:3,:3])
    _noarm = ~np.array([('Arm' in n) or ('Hand' in n) or ('Shoulder' in n) for n in dom])
    def _gap(Tq, Qq):
        # lowest point of his back under the shoulder blades vs under his hips (arms left out)
        Pq = skin(Tq, Qq, par, world, d['V'], d['ji'], d['jw']); Wq = fk(Tq, Qq, par)
        zs, zh = Wq[I['Spine2']][2,3], Wq[I['Hips']][2,3]
        up_ = Pq[_noarm & (np.abs(Pq[:,2] - zs) < 0.06) & (np.abs(Pq[:,0]) < 0.15)][:,1].min()
        lo_ = Pq[_noarm & (np.abs(Pq[:,2] - zh) < 0.06) & (np.abs(Pq[:,0]) < 0.15)][:,1].min()
        return up_ - lo_
    def _tip(Tq, Qq, deg):
        Wq = fk(Tq, Qq, par); hp = Wq[I['Hips']][:3,3]; a = np.radians(deg)
        Rx = np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
        T2, Q2 = Tq.copy(), Qq.copy(); T2[0] = hp + Rx @ (Tq[0] - hp); Q2[0] = mq(Rx @ qm(Qq[0])); return T2, Q2
    step = 8.0
    for _ in range(14):                      # small search: tip whichever way brings his upper back down to his hips' level
        g0 = abs(_gap(Tb, Qb)); best = None
        for sgn in (1, -1):
            T2, Q2 = _tip(Tb, Qb, sgn*step); g = abs(_gap(T2, Q2))
            if g < g0 and (best is None or g < best[0]): best = (g, T2, Q2)
        if best: Tb, Qb = best[1], best[2]
        else: step /= 2
        if step < 0.25: break
    yu, yb = _gap(Tb, Qb), 0.0
    print('upper back vs hips on the pad: %.3f m apart' % (yu - yb))
P = skin(Tb, Qb, par, world, d['V'], d['ji'], d['jw'])
lift_by = -P[back][:,1].min() + (BENCH_Y if KIND == 'bench' else 0)
Tb[0] = Tb[0] + up*lift_by
# knees up, feet flat
W = fk(Tb, Qb, par); hipz = W[I['Hips']][2,3]
FOOT_Z = float(os.environ.get('FOOT_Z', '0.42' if KIND == 'floor' else '0.40'))
for side, sx in (('Left', 1), ('Right', -1)):
    W = fk(Tb, Qb, par); hp = W[I[side+'UpLeg']][:3,3]
    ankle_y = world[I[side+'Foot']][1,3]
    wide = 0.05 if KIND == 'floor' else 0.16
    target = np.array([hp[0] + sx*wide, ankle_y, hipz + FOOT_Z + (0 if KIND == 'floor' else 0.05)])
    lift.leg(d, Tb, Qb, side, target, up + feet_dir*0.5 + lat*sx*0.15)
    set_world_rot(Tb, Qb, par, I[side+'Foot'], world[I[side+'Foot']][:3,:3])
    for n in ('ToeBase',):
        set_world_rot(Tb, Qb, par, I[side+n], world[I[side+n]][:3,:3])
lift.fist(d, Tb, Qb)

T = np.repeat(Tb[None], NF, 0); Q = np.repeat(Qb[None], NF, 0)
ELB = float(os.environ.get('ELB', '50'))          # upper arm angle out from his side at the bottom
miss = 0
for f in range(NF):
    s = phase(f)
    for side, sx in (('Left', 1), ('Right', -1)):
        W = fk(T[f], Q[f], par); S = W[I[side+'Arm']][:3,3]
        la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3])
        lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
        a = np.radians(ELB)
        dir_e = unit(lat*sx*np.sin(a) + feet_dir*np.cos(a))      # from his shoulder, out and toward his hips
        drop = (S[1] - 0.055) if KIND == 'floor' else float(os.environ.get('DIP', '0.08'))
        Eb = S + dir_e*np.sqrt(max(la*la - drop*drop, 0)) - up*drop
        bottom = Eb + up*lb + lat*(-sx)*0.02
        top = S + up*(la+lb)*0.97 + lat*(-sx)*0.01 + feet_dir*0.04
        target = bottom*(1-s) + top*s
        pole = unit(Eb - S)*(1-s) + (lat*sx + feet_dir*0.5)*s
        miss = max(miss, lift.reach(d, T[f], Q[f], side, target, pole))
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), -lat*sx)
print(KIND, 'hands reach their spots within %.3f m' % miss)
bells = lift.dumbbells(d)
props = []
if KIND == 'bench':
    W = fk(T[0], Q[0], par)
    props = [lift.bench(BENCH_Y, W[I['Head']][2,3] - 0.20, W[I['Hips']][2,3] + 0.34)]   # under his head to under his thighs
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if props:
        P = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); B = props[0]['V']
        on = (P[:,2] > B[:,2].min()) & (P[:,2] < B[:,2].max()) & (np.abs(P[:,0]) < np.ptp(B[:,0])/2)
        print('bench: pad top %.3f, lowest body point over the pad %.3f, pad width %.2f, length %.2f' % (B[:,1].max(), P[on][:,1].min(), np.ptp(B[:,0]), np.ptp(B[:,2])))
    if os.environ.get('VIEW'):
        lift.view(d, T, Q, bells + props, (0, 20, 34), ([[2.4,1.0,0.3],[0,0.35 + (BENCH_Y if KIND=='bench' else 0)*0.6,-0.1]], [[1.4,1.4,1.9],[0,0.3,-0.1]]), 'press.png', W=260, H=240)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', NF, 'frames')
