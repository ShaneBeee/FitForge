"""Goblet squat from Mixamo's Air Squat: a hex dumbbell held upright against his chest (pinned to the chest bone),
both hands cupping the top end (two-bone reach each frame). Also exports the plain bodyweight squat."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface
from adjust import fk, skin, set_world_rot, fromto, mq, qm
from glbmesh import load_glb
from scipy.spatial import cKDTree
GLB = '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'
d = surface.restore(rigio.load('/mnt/user-data/uploads/6ea47b1d-Air_Squat.fbx'), GLB)
par, names, world = d['par'], d['short'], d['world']
I = {n.replace('mixamorig_',''): i for i, n in enumerate(names)}
T, Q = d['T'].copy(), d['Q'].copy()
for f in range(1, len(Q)):
    fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
T_bw, Q_bw = T.copy(), Q.copy()      # bodyweight squat: as recorded
def unit(v): v = np.asarray(v, float); return v/np.linalg.norm(v)
def frame(a, b):
    a = unit(a); b = unit(b - np.dot(b, a)*a); return np.c_[a, b, np.cross(a, b)]

sp = I['Spine2']
W0 = fk(T[0], Q[0], par)
R0 = W0[sp][:3,:3] @ world[sp][:3,:3].T            # chest's turn from bind at frame 0
up0, fwd0, left0 = R0 @ [0,1.0,0], R0 @ [0,0,1.0], R0 @ [1.0,0,0]
FWD = float(os.environ.get('FWD', '0.30')); DOWN = float(os.environ.get('DOWN', '0.06'))
DBL = float(os.environ.get('DBL', '0.34')); K = DBL/0.30   # a heavier, bigger dumbbell than the curling ones
HALF = DBL/2 - 0.03*K                               # hands cup the top head, a few cm in from its end
FWD += 0.06*(K - 1)                                 # its bigger heads sit further out from his chest
c0 = W0[sp][:3,3] + fwd0*FWD - up0*DOWN             # dumbbell centre in front of his sternum at frame 0

# palm normal of each hand at bind: from the knuckle line, pointing away from the back of the hand
def palm_bind(side):
    h = I[side+'Hand']; v1 = world[I[side+'HandIndex1']][:3,3]-world[h][:3,3]; v2 = world[I[side+'HandPinky1']][:3,3]-world[h][:3,3]
    n = unit(np.cross(v1, v2))
    return n if np.dot(n, [0,-1,0]) > 0 else -n      # in the A-pose the palms face down
def fingers_bind(side):
    return unit(world[I[side+'HandMiddle1']][:3,3]-world[I[side+'Hand']][:3,3])

hands = {}
for side, sx in (('Left', 1), ('Right', -1)):
    # wrist below and outside the top head; fingers up the side of the head, palm facing the dumbbell
    wrist0 = c0 + up0*(HALF - 0.09) + left0*sx*(0.085 + 0.05*(K - 1)) + fwd0*0.01
    fingers_t = unit(up0*1.0 + fwd0*0.15 - left0*sx*0.25)
    palm_t = -left0*sx
    Rh0 = frame(fingers_t, palm_t) @ frame(fingers_bind(side), palm_bind(side)).T @ world[I[side+'Hand']][:3,:3]
    hands[side] = (wrist0, Rh0, sx)

def reach(Tf, Qf, side, target, pole):
    a, b, h = I[side+'Arm'], I[side+'ForeArm'], I[side+'Hand']
    W = fk(Tf, Qf, par); S, E, H = W[a][:3,3], W[b][:3,3], W[h][:3,3]
    la, lb = np.linalg.norm(E-S), np.linalg.norm(H-E)
    dv = target - S; dl = min(np.linalg.norm(dv), la+lb-1e-4); dn = dv/np.linalg.norm(dv)
    p = unit(pole - np.dot(pole, dn)*dn); x = (la*la-lb*lb+dl*dl)/(2*dl); y = np.sqrt(max(la*la-x*x, 0))
    E2 = S + dn*x + p*y
    set_world_rot(Tf, Qf, par, a, fromto(E-S, E2-S) @ W[a][:3,:3])
    W = fk(Tf, Qf, par)
    set_world_rot(Tf, Qf, par, b, fromto(W[h][:3,3]-W[b][:3,3], target-W[b][:3,3]) @ W[b][:3,:3])
    return np.linalg.norm(fk(Tf, Qf, par)[h][:3,3] - target)

miss = 0
for f in range(len(T)):
    W = fk(T[f], Q[f], par)
    M = W[sp] @ np.linalg.inv(W0[sp])                # chest movement since frame 0
    for side, (wrist0, Rh0, sx) in hands.items():
        target = (M @ np.r_[wrist0, 1])[:3]
        pole = M[:3,:3] @ (-up0*1.0 + left0*sx*0.6 - fwd0*0.3)
        miss = max(miss, reach(T[f], Q[f], side, target, pole))
        set_world_rot(T[f], Q[f], par, I[side+'Hand'], M[:3,:3] @ Rh0)
print('hands reach their spots within %.3f m' % miss)

# the dumbbell, upright, pinned to the chest bone
DB = load_glb('/mnt/user-data/uploads/3d913237-Meshy_AI_Hexagonal_Dumbbell_Remesh_20261219_texture_remesh_tri.glb')
toBind = world[sp] @ np.linalg.inv(W0[sp])
cb = (toBind @ np.r_[c0, 1])[:3]; ax = unit(toBind[:3,:3] @ up0); fw = unit(toBind[:3,:3] @ fwd0)
Rr = np.c_[ax, unit(np.cross(fw, ax)), fw]          # model x (handle) -> upright
sc = DBL / np.ptp(DB['V'][:,0])
dumbbell = dict(name='Dumbbell', V=(DB['V']-DB['V'].mean(0))*sc @ Rr.T + cb, pvi=DB['pvi'], N=DB['N'] @ Rr.T, UV=DB['UV'], tex=DB['tex'], joint=sp)

def check(stride=2):
    dom = np.array([n.replace('mixamorig_','') for n in np.array(names)[d['ji'][:,0]]])
    body = np.where(~np.array(['Hand' in n or 'ForeArm' in n for n in dom]))[0]
    tris = d['pvi'].reshape(-1,3); deep = (0, None, ''); close = 9
    for f in range(0, len(T), stride):
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        Nv = np.zeros_like(P); fn = np.cross(P[tris[:,1]]-P[tris[:,0]], P[tris[:,2]]-P[tris[:,0]])
        for k in range(3): np.add.at(Nv, tris[:,k], fn)
        Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
        M = fk(T[f], Q[f], par)[sp] @ np.linalg.inv(world[sp])
        Dw = (np.c_[dumbbell['V'], np.ones(len(dumbbell['V']))] @ M.T)[:,:3]
        dist, ii = cKDTree(P[body]).query(Dw); j = body[ii]
        dep = -((Dw - P[j]) * Nv[j]).sum(1); dep[dist > 0.03] = 0
        close = min(close, dist.min())
        if dep.max() > deep[0]: deep = (dep.max(), f, dom[j[dep.argmax()]])
    print('dumbbell: closest to body %.3f m; deepest inside %.3f m (frame %s, %s)' % ((close,) + deep))
if __name__ == '__main__':
    check()
    if os.environ.get('VIEW'):
        import lift
        d['I'] = I; d['world'] = world
        lo = int(np.argmin([fk(T[f], Q[f], par)[I['Hips']][1,3] for f in range(len(T))]))
        lift.view(d, T, Q, [dumbbell], (0, lo), ([[1.6,1.3,2.5],[0,0.9,0.1]], [[2.6,1.1,0.2],[0,0.8,0.1]]), 'gob.png', W=260, H=300)
    if os.environ.get('WRITE'):
        rigio.write(os.environ['WRITE'], d, T, Q, [dumbbell]); print('written', len(T), 'frames')
