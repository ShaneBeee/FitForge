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

def roll_forearm(d, Tf, Qf, side, thumb_t, share=0.7):
    """Turn the forearm about its own length toward where the thumb should point (the forearm turns with the
    hand, as the real bones do), so the hand isn't left twisting against it."""
    I, par, world = d['I'], d['par'], d['world']
    b, h = I[side+'ForeArm'], I[side+'Hand']
    W = fk(Tf, Qf, par); ax = unit(W[h][:3,3] - W[b][:3,3])
    thumb_b = world[I[side+'HandIndex1']][:3,3] - world[I[side+'HandPinky1']][:3,3]
    cur = W[b][:3,:3] @ world[b][:3,:3].T @ thumb_b
    cur = cur - np.dot(cur, ax)*ax; tgt = np.asarray(thumb_t, float) - np.dot(thumb_t, ax)*ax
    if np.linalg.norm(cur) < 1e-6 or np.linalg.norm(tgt) < 1e-6: return
    cur, tgt = unit(cur), unit(tgt)
    phi = np.arctan2(np.dot(np.cross(cur, tgt), ax), np.dot(cur, tgt))*share
    K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); R = np.eye(3) + np.sin(phi)*K + (1-np.cos(phi))*K@K
    set_world_rot(Tf, Qf, par, b, R @ W[b][:3,:3])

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

CHAIRGLB = '/home/claude/assets/chair.glb'
CHAIR_SEAT = 0.40          # seat-top height for Chip (his shin is about 0.34 m)
def chair(x=0.0, z=0.0, yaw=0.0, seat=CHAIR_SEAT):
    """The gym chair, standing on the floor, seat top at `seat`. Unturned, its front faces +z; yaw (degrees) turns
    it about the vertical. (x, z) is the middle of the seat's front edge."""
    G = load_glb(CHAIRGLB); V = G['V'].copy(); N = G['N'].copy()
    V[:,1] -= V[:,1].min()
    zmid = (V[:,2].min() + V[:,2].max())/2
    front = V[V[:,2] > zmid]                                   # front half: the seat, not the backrest
    top = front[:,1].max(); V *= seat/top
    seatv = V[(V[:,1] > seat - 0.02) & (V[:,2] > zmid*seat/top)]
    V[:,0] -= (V[:,0].max() + V[:,0].min())/2; V[:,2] -= seatv[:,2].max()
    a = np.radians(yaw); R = np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
    V = V @ R.T + [x, 0, z]; N = N @ R.T
    return dict(name='Chair', V=V, pvi=G['pvi'], N=N, UV=G['UV'], tex=G['tex'], texname='Chair')

def bench(top_y, z_from, z_to, x=0.0, across=False, z=0.0):
    """The flat bench, pad running along z from z_from to z_to, pad top at top_y.
    across=True: pad runs along x instead (z_from..z_to are then x limits), centred at depth z."""
    FB = load_glb(BENCHGLB)
    V = FB['V'].copy(); V[:,1] -= V[:,1].min()
    ext = np.ptp(V, 0); along = 0 if ext[0] > ext[2] else 2
    Rb = np.array([[0,0,-1],[0,1,0],[1,0,0.0]]) if along == 0 else np.eye(3)
    V = V @ Rb.T; N = FB['N'] @ Rb.T
    V *= top_y / V[:,1].max()
    # stretch so the padded top (not the frame and wheels under it) spans z_from..z_to
    pad = V[:,1] > V[:,1].max() - 0.04*top_y/0.44
    s = (z_to - z_from)/np.ptp(V[pad][:,2]); V[:,2] = (V[:,2] - V[pad][:,2].min())*s + z_from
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
        if e.get('ji') is not None:
            M = np.stack([W[j] @ np.linalg.inv(d['world'][j]) for j in range(len(W))])
            Vh = np.c_[e['V'], np.ones(len(e['V']))]
            out.append(np.einsum('vk,vkab,vb->va', e['jw'], M[e['ji']], Vh)[:,:3]); continue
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
                CC.append(np.tile(tuple(255*np.array(e['rgb'])) if e.get('rgb') is not None and 'Bar' not in e['name'] else (110,112,118) if 'Dumbbell' in e['name'] else (60,62,66), (len(Vw),1)))
            ims.append(render(np.vstack(PP), np.vstack(TT), np.vstack(CC).astype(float), np.array(e_), np.array(t_), W=W, H=H, fov=fov))
        rows.append(np.hstack(ims))
    Image.fromarray(np.vstack(rows)).save(out)

def kettlebell(r=0.105, handle_r=0.075, tube=0.016, n=28):
    """Bell centred at the origin, handle up (+y), handle's span along x. Returns V, faces, N."""
    V = []; N = []; F = []
    # bell: a sphere with its bottom cut flat
    rows, cols = n//2, n
    base = len(V)
    for i in range(rows + 1):
        th = np.pi*i/rows
        for j in range(cols):
            ph = 2*np.pi*j/cols
            p = np.array([np.sin(th)*np.cos(ph), np.cos(th), np.sin(th)*np.sin(ph)])
            q = p*r; nn = p.copy()
            if q[1] < -0.8*r: q[1] = -0.8*r; nn = np.array([0, -1.0, 0])
            V.append(q); N.append(nn)
    for i in range(rows):
        for j in range(cols):
            a = base + i*cols + j; b = base + i*cols + (j+1) % cols; c = a + cols; e = b + cols
            F += [(a, c, b), (b, c, e)]
    # handle: most of a torus standing on top of the bell
    base = len(V); cy = r*0.55 + handle_r*0.55
    us, vs = 24, 12
    for i in range(us + 1):
        u = np.pi*(-0.15 + 1.3*i/us)                        # arch over the top, ends tucked into the bell
        cc = np.array([np.cos(u)*handle_r, cy + np.sin(u)*handle_r*0.85, 0])
        tang = unit(np.array([-np.sin(u)*handle_r, np.cos(u)*handle_r*0.85, 0]))
        nrm1 = np.array([0, 0, 1.0]); nrm2 = np.cross(tang, nrm1)
        for j in range(vs):
            v = 2*np.pi*j/vs
            dirv = np.cos(v)*nrm1 + np.sin(v)*nrm2
            V.append(cc + dirv*tube); N.append(dirv)
    for i in range(us):
        for j in range(vs):
            a = base + i*vs + j; b = base + i*vs + (j+1) % vs; c = a + vs; e = b + vs
            F += [(a, b, c), (b, e, c)]
    V = np.array(V); N = np.array(N); F = np.array(F)
    # make every face wind outward
    cen = V[F].mean(1); fn = np.cross(V[F[:,1]] - V[F[:,0]], V[F[:,2]] - V[F[:,0]])
    flip = (fn*N[F].mean(1)).sum(1) < 0; F[flip] = F[flip][:, [0, 2, 1]]
    return V, F, N, np.array([0, cy + handle_r*0.85, 0])     # also the top of the handle's arch (where the hands go)

def flat_hand(d, Tf, Qf, side, long_t, palm_t):
    """Hand open and flat: fingers straight along long_t, palm facing palm_t (e.g. down onto the floor)."""
    I, par, world = d['I'], d['par'], d['world']
    h = I[side+'Hand']
    long_b = unit(world[I[side+'HandMiddle1']][:3,3] - world[h][:3,3])
    n = unit(np.cross(world[I[side+'HandIndex1']][:3,3] - world[h][:3,3], world[I[side+'HandPinky1']][:3,3] - world[h][:3,3]))
    palm_b = n if np.dot(n, [0, -1.0, 0]) > 0 else -n                 # in the A-pose the palms face down
    R = frame(long_t, palm_t) @ frame(long_b, palm_b).T
    set_world_rot(Tf, Qf, par, h, R @ world[h][:3,:3])
    for nme, i in I.items():
        if nme.startswith(side+'Hand') and nme != side+'Hand':
            set_world_rot(Tf, Qf, par, i, R @ world[i][:3,:3])
