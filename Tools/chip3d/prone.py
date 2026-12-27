"""Chest-supported row on the Meshy adjustable incline bench (backrest at 36 degrees).
Mixamo's Laying turned face-down, tipped up to the backrest's angle and laid on it with his chest on the pad,
shoulders just past the top edge; legs straddle the seat with toes planted on the floor behind it, facing the bench.
Both arms row dumbbells from a straight hang up beside his ribs."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, skin, mq, qm, set_world_rot
from glbmesh import load_glb
d, T0, Q0 = lift.load('/mnt/user-data/uploads/c1f74995-Laying.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = 75
def phase(f):
    if f < 10: return 0.0
    if f < 32: return smooth((f-10)/22)
    if f < 40: return 1.0
    if f < 70: return 1 - smooth((f-40)/30)
    return 0.0
def rx(deg):
    a = np.radians(deg); return np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
def ry(deg):
    a = np.radians(deg); return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
ANG = 36.0
up = np.array([0, 1.0, 0]); down = -up; lat = np.array([1.0, 0, 0])
R = rx(ANG); n_surf = R @ up; tofeet = R @ np.array([0, 0, 1.0]); tohead = -tofeet

# the incline bench, as in the incline press: seat 0.45 m high
IB = load_glb('/mnt/user-data/uploads/Meshy_AI_Bench_Remesh_10k_20261219_texture_remesh_tri.glb')
sc = 0.45/0.71; BV = (IB['V'] - [0, IB['V'][:,1].min(), 0])*sc
A = np.array([0, 0.80, 0.25])*sc                     # on the backrest's top surface
EDGE = np.array([0, 1.42, -0.58])*sc                  # the backrest's top edge, centre

# face-down, then tipped up to the backrest
Tb, Qb = T0[0].copy(), Q0[0].copy()
hip0 = fk(Tb, Qb, par)[I['Hips']][:3,3].copy()
Rf = R @ np.diag([-1.0, -1.0, 1.0])
Tb[0] = hip0 + Rf @ (Tb[0] - hip0); Qb[0] = mq(Rf @ qm(Qb[0]))
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
chest = np.isin(dom, ['Spine', 'Spine1', 'Spine2'])
P = skin(Tb, Qb, par, world, d['V'], d['ji'], d['jw'])
Tb[0] = Tb[0] + n_surf*(-((P[chest] - A) @ n_surf).min())          # chest resting on the pad
W = fk(Tb, Qb, par); Sm = (W[I['LeftArm']][:3,3] + W[I['RightArm']][:3,3])/2
Tb[0] = Tb[0] + tohead*(np.dot(EDGE - Sm, tohead) + float(os.environ.get('PAST', '0.03')))   # shoulders just past the top edge
# legs: straddling the seat, toes on the floor behind it, feet pointing toward the bench
for side in ('Left', 'Right'):
    W = fk(Tb, Qb, par); hp = W[I[side+'UpLeg']][:3,3]; sx = np.sign(hp[0])     # face-down, his left is -x
    ankle = np.array([hp[0] + sx*float(os.environ.get('WIDE', '0.16')), 0.13, W[I['Hips']][2,3] + float(os.environ.get('BACK', '0.55'))])
    lift.leg(d, Tb, Qb, side, ankle, np.array([sx*0.2, 0.0, -1.0]))
    set_world_rot(Tb, Qb, par, I[side+'Foot'], rx(-float(os.environ.get('TOE', '50'))) @ ry(180) @ world[I[side+'Foot']][:3,:3])
    Wf = fk(Tb, Qb, par)
    set_world_rot(Tb, Qb, par, I[side+'ToeBase'], ry(180) @ world[I[side+'ToeBase']][:3,:3])   # toes flat on the floor
W = fk(Tb, Qb, par)
T = np.repeat(Tb[None], NF, 0); Q = np.repeat(Qb[None], NF, 0)
miss = 0
for f in range(NF):
    lift.fist(d, T[f], Q[f]); s = phase(f)
    for side in ('Left', 'Right'):
        S = fk(T[f], Q[f], par)[I[side+'Arm']][:3,3]; sx = np.sign(S[0])
        la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3])
        lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
        bottom = S + down*(la+lb)*0.96 + lat*sx*0.03
        top = S + tofeet*float(os.environ.get('TOP_BACK', '0.16')) - n_surf*0.10 + lat*sx*0.10
        arc = np.sin(np.pi*s)
        target = bottom*(1-s) + top*s + lat*sx*0.05*arc
        miss = max(miss, lift.reach(d, T[f], Q[f], side, target, up*0.8 + tofeet*0.6 + lat*sx*0.3))
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), np.array([0, 0, -1.0]))
print('hands within %.3f m' % miss)
bells = lift.dumbbells(d)
props = [dict(name='InclineBench', V=BV, pvi=IB['pvi'], N=IB['N'], UV=IB['UV'], tex=IB['tex'])]
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    from scipy.spatial import cKDTree
    Pp = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    tree = cKDTree(BV); dist, _ = tree.query(Pp[chest])
    print('lowest body point %.3f; chest to bench %.3f m' % (Pp[:,1].min(), dist.min()))
    for f in (0, 36):
        Wq = fk(T[f], Q[f], par); print('frame', f, 'bells lowest', min(v[:,1].min() for v in lift.world_extras(d, T[f], Q[f], bells)).round(3))
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells + props, (0, 20, 36), ([[2.6,1.2,0.4],[0,0.6,0.0]], [[-1.6,1.4,-1.9],[0,0.6,0.0]]), 'prone.png')
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', NF, 'frames')
if os.environ.get('PEN'):
    from scipy.spatial import cKDTree
    Pp = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    tree = cKDTree(BV); dist, j = tree.query(Pp)
    dep = -((Pp - BV[j]) * IB['N'][j]).sum(1); dep[dist > 0.04] = 0
    for part in ('Hips','LeftUpLeg','RightUpLeg','LeftLeg','RightLeg','LeftFoot','RightFoot','Spine1','Spine2'):
        m = dom == part; print(part, 'deepest into bench %.3f' % dep[m].max())
