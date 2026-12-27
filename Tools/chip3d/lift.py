"""Shared helpers for the hand-animated dumbbell demos (row, lunge, presses).
Fists come from the Mixamo bicep curl (its fingers wrap a handle); arms are placed with two-bone reaches;
each hand is turned so the forearm runs into the hand and the thumb points where the grip needs it."""
import sys, io, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface
from adjust import fk, skin, set_world_rot, fromto
from glbmesh import load_glb
from scipy.spatial import cKDTree

GLB = '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'
DBGLB = '/mnt/user-data/uploads/3d913237-Meshy_AI_Hexagonal_Dumbbell_Remesh_20261219_texture_remesh_tri.glb'
BENCHGLB = '/mnt/user-data/uploads/Meshy_AI_Flat_Bench_Remesh_10k_20261219_texture_remesh_tri.glb'
CURL = '/mnt/user-data/uploads/184dceed-Bicep_Curl.fbx'

def unit(v): v = np.asarray(v, float); return v/np.linalg.norm(v)
def frame(a, b):
    a = unit(a); b = unit(b - np.dot(b, a)*a); return np.c_[a, b, np.cross(a, b)]
def smooth(t): t = np.clip(t, 0, 1); return t*t*t*(t*(6*t-15)+10)

def load(path):
    d = surface.restore(rigio.load(path), GLB)
    T, Q = d['T'].copy(), d['Q'].copy()
    for f in range(1, len(Q)):
        fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
    d['I'] = {n.replace('mixamorig_',''): i for i, n in enumerate(d['short'])}
    return d, T, Q

_curl = rigio.load(CURL)
_curlI = {n.replace('mixamorig_',''): i for i, n in enumerate(_curl['short'])}
def fist(d, Tf, Qf, sides=('Left', 'Right')):
    """Copy the curl's gripping fingers (and thumbs) onto this pose."""
    for n, i in d['I'].items():
        if any(n.startswith(sd+'Hand') for sd in sides) and n not in ('LeftHand', 'RightHand'):
            Qf[i] = _curl['Q'][0][_curlI[n]]

def reach(d, Tf, Qf, side, target, pole):
    I, par = d['I'], d['par']
    a, b, h = I[side+'Arm'], I[side+'ForeArm'], I[side+'Hand']
    W = fk(Tf, Qf, par); S, E, H = W[a][:3,3], W[b][:3,3], W[h][:3,3]
    la, lb = np.linalg.norm(E-S), np.linalg.norm(H-E)
    dv = target - S; dl = min(np.linalg.norm(dv), la+lb-1e-4); dn = dv/np.linalg.norm(dv)
    p = unit(pole - np.dot(pole, dn)*dn); x = (la*la-lb*lb+dl*dl)/(2*dl); y = np.sqrt(max(la*la-x*x, 0))
    E2 = S + dn*x + p*y
    set_world_rot(Tf, Qf, d['par'], a, fromto(E-S, E2-S) @ W[a][:3,:3])
    W = fk(Tf, Qf, par)
    set_world_rot(Tf, Qf, d['par'], b, fromto(W[h][:3,3]-W[b][:3,3], target-W[b][:3,3]) @ W[b][:3,:3])
    return np.linalg.norm(fk(Tf, Qf, par)[h][:3,3] - target)

def leg(d, Tf, Qf, side, target, pole):
    """Two-bone reach for a leg: hip -> knee -> ankle."""
    I, par = d['I'], d['par']
    a, b, h = I[side+'UpLeg'], I[side+'Leg'], I[side+'Foot']
    W = fk(Tf, Qf, par); S, E, H = W[a][:3,3], W[b][:3,3], W[h][:3,3]
    la, lb = np.linalg.norm(E-S), np.linalg.norm(H-E)
    dv = target - S; dl = min(np.linalg.norm(dv), la+lb-1e-4); dn = dv/np.linalg.norm(dv)
    p = unit(pole - np.dot(pole, dn)*dn); x = (la*la-lb*lb+dl*dl)/(2*dl); y = np.sqrt(max(la*la-x*x, 0))
    E2 = S + dn*x + p*y
    set_world_rot(Tf, Qf, par, a, fromto(E-S, E2-S) @ W[a][:3,:3])
    W = fk(Tf, Qf, par)
    set_world_rot(Tf, Qf, par, b, fromto(W[h][:3,3]-W[b][:3,3], target-W[b][:3,3]) @ W[b][:3,:3])

_grip = {}
def grip_bind(d, side):
    """In bind space: the hand's long axis (wrist to middle knuckle) and the fist's handle axis, pointing out the thumb side."""
    if side in _grip: return _grip[side]
    I, par, world = d['I'], d['par'], d['world']
    T0, Q0 = d['T'][0].copy(), d['Q'][0].copy(); fist(d, T0, Q0)
    P = skin(T0, Q0, par, world, d['V'], d['ji'], d['jw']); W = fk(T0, Q0, par); h = I[side+'Hand']
    fingers = [I[side+'Hand%s%d' % (n, k)] for n in ('Index','Middle','Ring','Pinky') for k in (1,2,3)]
    pts = P[np.isin(d['ji'][:,0], fingers)]; c = pts.mean(0); axis = np.linalg.svd(pts-c)[2][0]
    toBind = world[h] @ np.linalg.inv(W[h])
    cb = (toBind @ np.r_[c, 1])[:3]; ab = unit(toBind[:3,:3] @ axis)
    thumb = world[I[side+'HandIndex1']][:3,3] - world[I[side+'HandPinky1']][:3,3]
    if np.dot(ab, thumb) < 0: ab = -ab
    long_b = unit(world[I[side+'HandMiddle1']][:3,3] - world[h][:3,3])
    _grip[side] = (long_b, ab, cb)
    return _grip[side]

def orient_hand(d, Tf, Qf, side, long_t, thumb_t):
    long_b, ab, _ = grip_bind(d, side); h = d['I'][side+'Hand']
    R = frame(long_t, thumb_t) @ frame(long_b, ab).T @ d['world'][h][:3,:3]
    set_world_rot(Tf, Qf, d['par'], h, R)

def forearm(d, Tf, Qf, side):
    W = fk(Tf, Qf, d['par']); return unit(W[d['I'][side+'Hand']][:3,3] - W[d['I'][side+'ForeArm']][:3,3])

_DB = None
def dumbbells(d, length=0.30, sides=('Left', 'Right')):
    """A hex dumbbell in each fist, pinned to the hand bone."""
    global _DB
    if _DB is None: _DB = load_glb(DBGLB)
    out = []
    for side in sides:
        _, a, cb = grip_bind(d, side)
        tmp = np.array([0,0,1.0]) if abs(a[2]) < 0.9 else np.array([1.0,0,0]); u = unit(np.cross(a, tmp)); w = np.cross(a, u)
        Rr = np.c_[a, u, w]; sc = length/np.ptp(_DB['V'][:,0])
        out.append(dict(name=side+'Dumbbell', V=(_DB['V']-_DB['V'].mean(0))*sc @ Rr.T + cb, pvi=_DB['pvi'],
                        N=_DB['N'] @ Rr.T, UV=_DB['UV'], tex=_DB['tex'], texname='Dumbbell', joint=d['I'][side+'Hand']))
    return out

def bench(top_y, z_from, z_to, x=0.0, across=False, z=0.0):
    """The flat bench, pad running along z from z_from to z_to, pad top at top_y.
    across=True: pad runs along x instead (z_from..z_to are then x limits), centred at depth z."""
    FB = load_glb(BENCHGLB)
    V = FB['V'].copy(); V[:,1] -= V[:,1].min()
    ext = np.ptp(V, 0); along = 0 if ext[0] > ext[2] else 2
    Rb = np.array([[0,0,-1],[0,1,0],[1,0,0.0]]) if along == 0 else np.eye(3)
    V = V @ Rb.T; N = FB['N'] @ Rb.T
    V *= top_y / V[:,1].max()
    s = (z_to - z_from)/np.ptp(V[:,2]); V[:,2] = (V[:,2]-V[:,2].min())*s + z_from
    V[:,0] -= (V[:,0].max()+V[:,0].min())/2 - x
    if across:
        Ra = np.array([[0,0,1],[0,1,0],[-1,0,0.0]]); V = V @ Ra.T; N = N @ Ra.T; V[:,2] += z - x*0 - (V[:,2].max()+V[:,2].min())/2
    return dict(name='Bench', V=V, pvi=FB['pvi'], N=N, UV=FB['UV'], tex=FB['tex'])

def box(name, center, size, R=np.eye(3), rgb=(0.1, 0.1, 0.11), rough=0.7, metal=0.0):
    """A plain box (pads, frames, rollers) as a static extra."""
    c = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * np.asarray(size)/2
    faces = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    V = []; N = []
    for q in faces:
        a, b, c_, d_ = (c[i] for i in q); n = np.cross(b-a, c_-a); n /= np.linalg.norm(n)
        if np.dot(n, a + c_ - 0) < 0: a, b, c_, d_ = a, d_, c_, b; n = -n
        for t in ((a, b, c_), (a, c_, d_)): V += list(t); N += [n]*3
    V = np.array(V) @ np.asarray(R).T + center; N = np.array(N) @ np.asarray(R).T
    return dict(name=name, V=V, pvi=np.arange(len(V)), N=N, rgb=rgb, rough=rough, metal=metal)

def world_extras(d, Tf, Qf, extras):
    W = fk(Tf, Qf, d['par']); out = []
    for e in extras:
        M = W[e['joint']] @ np.linalg.inv(d['world'][e['joint']]) if e.get('joint') is not None else np.eye(4)
        out.append((np.c_[e['V'], np.ones(len(e['V']))] @ M.T)[:,:3])
    return out

def check(d, T, Q, bells, stride=3, fixed=()):
    """Deepest a dumbbell sinks into his body (hands/forearms ignored), into any fixed prop, and the floor."""
    I, par, world = d['I'], d['par'], d['world']
    dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
    body = np.where(~np.array(['Hand' in n or 'ForeArm' in n for n in dom]))[0]
    tris = d['pvi'].reshape(-1,3); deep = (0, None, ''); close = 9; floor = 9; bodyfloor = 9
    for f in range(0, len(T), stride):
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        bodyfloor = min(bodyfloor, P[:,1].min())
        Nv = np.zeros_like(P); fn = np.cross(P[tris[:,1]]-P[tris[:,0]], P[tris[:,2]]-P[tris[:,0]])
        for k in range(3): np.add.at(Nv, tris[:,k], fn)
        Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
        tree = cKDTree(P[body])
        for Dw in world_extras(d, T[f], Q[f], bells):
            floor = min(floor, Dw[:,1].min())
            dist, ii = tree.query(Dw); j = body[ii]
            dep = -((Dw - P[j]) * Nv[j]).sum(1); dep[dist > 0.03] = 0
            close = min(close, dist.min())
            if dep.max() > deep[0]: deep = (dep.max(), f, dom[j[dep.argmax()]])
    print('dumbbells: closest to body %.3f m; deepest inside %.3f m (frame %s, %s); lowest dumbbell point %.3f m; lowest body point %.3f m'
          % ((close,) + deep + (floor, bodyfloor)))

def view(d, T, Q, extras, frames, cams, out, W=260, H=300, fov=45):
    from raster import render
    from PIL import Image
    tx = np.asarray(Image.open(io.BytesIO(d['body_tex']['color'])).convert('RGB')).astype(float); s_ = tx.shape[0]-1
    vc = np.zeros((len(d['V']),3)); vc[d['pvi']] = tx[((1-d['UV'][:,1])*s_).astype(int).clip(0,s_), (d['UV'][:,0]*s_).astype(int).clip(0,s_)]
    rows = []
    for e_, t_ in cams:
        ims = []
        for f in frames:
            P = skin(T[f], Q[f], d['par'], d['world'], d['V'], d['ji'], d['jw'])
            PP = [P]; TT = [d['pvi'].reshape(-1,3)]; CC = [vc]; n = len(P)
            for e, Vw in zip(extras, world_extras(d, T[f], Q[f], extras)):
                PP.append(Vw); TT.append(e['pvi'].reshape(-1,3)+n); n += len(Vw)
                CC.append(np.tile((110,112,118) if 'Dumbbell' in e['name'] else (60,62,66), (len(Vw),1)))
            ims.append(render(np.vstack(PP), np.vstack(TT), np.vstack(CC).astype(float), np.array(e_), np.array(t_), W=W, H=H, fov=fov))
        rows.append(np.hstack(ims))
    Image.fromarray(np.vstack(rows)).save(out)
