"""Incline and decline dumbbell presses. Mixamo's Laying (held still) tipped about his hips onto a bench built
from padded boxes: KIND=incline (back raised 35 degrees, seat under him, feet flat on the floor) or
KIND=decline (head down 18 degrees, knees bent with his ankles hooked under a roller pad).
The arms press square to his chest, like the flat bench press."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, skin, set_world_rot, mq, qm
d, T0, Q0 = lift.load('/mnt/user-data/uploads/c1f74995-Laying.fbx')
I, par, world = d['I'], d['par'], d['world']
KIND = os.environ.get('KIND', 'incline')
ANG = float(os.environ.get('ANG', '36' if KIND == 'incline' else '-18'))   # 36 matches the Meshy incline bench's backrest
NF = 75
def phase(f):
    if f < 8: return 0.0
    if f < 30: return smooth((f-8)/22)
    if f < 38: return 1.0
    if f < 68: return 1 - smooth((f-38)/30)
    return 0.0
def rx(deg):
    a = np.radians(deg); return np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
R = rx(ANG); up0 = np.array([0, 1.0, 0]); lat = np.array([1.0, 0, 0])
nrm = R @ up0; tofeet = R @ np.array([0, 0, 1.0]); tohead = -tofeet

Tb, Qb = T0[0].copy(), Q0[0].copy()
hip0 = fk(Tb, Qb, par)[I['Hips']][:3,3].copy()
Tb[0] = hip0 + R @ (Tb[0] - hip0); Qb[0] = mq(R @ qm(Qb[0]))
dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
P = skin(Tb, Qb, par, world, d['V'], d['ji'], d['jw']); hip = fk(Tb, Qb, par)[I['Hips']][:3,3]
if KIND == 'incline':
    SEAT_Y = 0.46
    butt = np.isin(dom, ['Hips', 'LeftUpLeg', 'RightUpLeg']) & (np.abs(P[:,2] - hip[2]) < 0.15)
    Tb[0] = Tb[0] + up0*(SEAT_Y - P[butt][:,1].min())
else:
    Tb[0] = Tb[0] + up0*(0.70 - hip[1])
P = skin(Tb, Qb, par, world, d['V'], d['ji'], d['jw']); W = fk(Tb, Qb, par); hip = W[I['Hips']][:3,3]
trunk = np.isin(dom, ['Hips', 'Spine', 'Spine1', 'Spine2'])
back_off = ((P[trunk] - hip) @ nrm).min()            # his back surface, measured along the chest normal

# legs
for side, sx in (('Left', 1), ('Right', -1)):
    W = fk(Tb, Qb, par); hp = W[I[side+'UpLeg']][:3,3]
    if KIND == 'incline':
        target = np.array([hp[0] + sx*0.16, world[I[side+'Foot']][1,3], hip[2] + float(os.environ.get('FOOT_Z', '0.40'))])
        lift.leg(d, Tb, Qb, side, target, up0 + np.array([0, 0, 0.5]) + lat*sx*0.15)
        set_world_rot(Tb, Qb, par, I[side+'Foot'], world[I[side+'Foot']][:3,:3])
    else:
        target = np.array([hp[0] + sx*0.06, hip[1] - 0.20, hip[2] + 0.62])
        lift.leg(d, Tb, Qb, side, target, up0*1.0 + np.array([0, 0, 0.3]))
        set_world_rot(Tb, Qb, par, I[side+'Foot'], rx(-25) @ world[I[side+'Foot']][:3,:3])
    set_world_rot(Tb, Qb, par, I[side+'ToeBase'], fk(Tb, Qb, par)[I[side+'Foot']][:3,:3] @ world[I[side+'Foot']][:3,:3].T @ world[I[side+'ToeBase']][:3,:3])
lift.fist(d, Tb, Qb)

T = np.repeat(Tb[None], NF, 0); Q = np.repeat(Qb[None], NF, 0)
ELB = 50; DIP = 0.08
for f in range(NF):
    s = phase(f)
    for side, sx in (('Left', 1), ('Right', -1)):
        W = fk(T[f], Q[f], par); S = W[I[side+'Arm']][:3,3]
        la = np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3])
        lb = np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3])
        a = np.radians(ELB); dir_e = unit(lat*sx*np.sin(a) + tofeet*np.cos(a))
        Eb = S + dir_e*np.sqrt(la*la - DIP*DIP) - nrm*DIP
        bottom = Eb + nrm*lb - lat*sx*0.02
        pdir = unit(nrm*0.55 + up0*0.45)                # press path leans toward straight up
        top = S + pdir*(la+lb)*0.97 - lat*sx*0.01 + tofeet*0.04
        target = bottom*(1-s) + top*s
        pole = unit(Eb - S)*(1-s) + (lat*sx + tofeet*0.5)*s
        lift.reach(d, T[f], Q[f], side, target, pole)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), -lat*sx)
bells = lift.dumbbells(d)

# the bench: padded boxes on a steel frame
PADC = (0.09, 0.09, 0.10); STEEL = (0.35, 0.37, 0.40)
W = fk(T[0], Q[0], par); hip = W[I['Hips']][:3,3]; th = 0.07
Rb = np.c_[lat, nrm, tofeet]                         # box axes: across, thickness, along his body
props = []
back_len = 0.78 if KIND == 'incline' else 0.95
c_back = hip + nrm*(back_off - th/2) + tohead*(back_len/2 - (0.06 if KIND == 'incline' else 0.20))
if KIND == 'decline': props.append(lift.box('BackPad', c_back, (0.30, th, back_len), Rb, PADC))
low_back = c_back - tohead*back_len/2 - nrm*th/2       # lower end of the backrest, underside
INCLINE_GLB = '/mnt/user-data/uploads/Meshy_AI_Bench_Remesh_10k_20261219_texture_remesh_tri.glb'
if KIND == 'incline':
    # the Meshy adjustable incline bench: scaled so its seat is 0.45 m high, slid along z until the
    # backrest's top surface lies under his back
    from glbmesh import load_glb
    IB = load_glb(INCLINE_GLB); V = IB['V'] - [0, IB['V'][:,1].min(), 0]
    sc = 0.45 / 0.71; V = V*sc
    A = np.array([0, 0.80*sc, 0.25*sc])             # a point on the backrest's top surface (pad top 0.80 at z 0.25, unscaled)
    Pb = hip + nrm*back_off
    dz = -np.dot(A - Pb, nrm) / nrm[2]
    V = V + [0, 0, dz]
    props = [dict(name='InclineBench', V=V, pvi=IB['pvi'], N=IB['N'], UV=IB['UV'], tex=IB['tex'])]
else:
    feet_end = c_back + tofeet*back_len/2
    for nm, pt in (('FootPost', feet_end), ('HeadPost', c_back + tohead*back_len*0.35)):
        pt = pt - nrm*th/2; props.append(lift.box(nm, np.array([0, pt[1]/2, pt[2]]), (0.06, pt[1], 0.06), np.eye(3), STEEL, 0.35, 1))
    ank = (W[I['LeftFoot']][:3,3] + W[I['RightFoot']][:3,3])/2
    props.append(lift.box('Roller', ank + np.array([0, 0.075, -0.02]), (0.42, 0.08, 0.08), np.eye(3), PADC))
    props.append(lift.box('RollerPost', np.array([0, (ank[1]+0.03)/2, ank[2] - 0.02]), (0.05, ank[1]+0.03, 0.05), np.eye(3), STEEL, 0.35, 1))
    props.append(lift.box('Base', np.array([0, 0.02, (ank[2] + c_back[2] - back_len*0.35)/2]), (0.10, 0.04, abs(ank[2] - (c_back[2] - back_len*0.35)) + 0.3), np.eye(3), STEEL, 0.35, 1))
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    Pp = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); print('lowest body point %.3f; head at %.2f' % (Pp[:,1].min(), W[I['Head']][1,3]))
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells + props, (0, 20, 34), ([[2.4,1.1,0.2],[0,0.65,-0.1]], [[1.5,1.5,1.9],[0,0.6,-0.1]]), 'incline.png')
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', NF, 'frames')
