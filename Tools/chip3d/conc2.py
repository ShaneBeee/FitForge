"""Seated concentration curl on the athletic Chip.
Base posture: Mixamo's Male Sitting Pose. Working arm: Mixamo's bicep curl (right rep), turned so the elbow
stays braced on the inside of his right thigh. Left hand rests on the left knee. Real bench and hex dumbbell."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface
from adjust import qm, mq, fromto, skin, fk
from glbmesh import load_glb
from scipy.spatial import cKDTree
GLB = '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'
ds = surface.restore(rigio.load('/mnt/user-data/uploads/46782f1b-Male_Sitting_Pose.fbx'), GLB)
dc = rigio.load('/mnt/user-data/uploads/184dceed-Bicep_Curl.fbx')
par, names, world = ds['par'], ds['short'], ds['world']
I = {n.replace('mixamorig_',''): i for i, n in enumerate(names)}
T0, Q0 = ds['T'][0], ds['Q'][0]
Tm, Qm = dc['T'], dc['Q']
Wm = [fk(Tm[f], Qm[f], par) for f in range(len(Tm))]
def unit(v): v = np.asarray(v, float); return v/np.linalg.norm(v)
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
def frame(a, b):
    a = unit(a); b = unit(b - np.dot(b,a)*a); return np.c_[a, b, np.cross(a, b)]
def ik(S, Tg, la, lb, pole):
    dv = Tg-S; dl = min(np.linalg.norm(dv), la+lb-1e-4); dn = dv/np.linalg.norm(dv)
    p = unit(pole - np.dot(pole,dn)*dn); x = (la*la-lb*lb+dl*dl)/(2*dl); y = np.sqrt(max(la*la-x*x, 0))
    return S + dn*x + p*y
LEN = lambda a, b: np.linalg.norm(world[a][:3,3] - world[b][:3,3])

def solve(over):
    """World rotations/positions: the sitting pose, except joints in `over` (name -> f(R, P) giving a world rotation)."""
    R = [None]*len(par); P = [None]*len(par)
    for i in range(len(par)):
        if par[i] < 0: P[i] = T0[0] - np.array([0, HIP_DROP if over else 0, 0]); base = qm(Q0[i])
        else: P[i] = P[par[i]] + R[par[i]] @ T0[i]; base = R[par[i]] @ qm(Q0[i])
        n = names[i].replace('mixamorig_','')
        R[i] = over[n](R, P, i, base) if n in over else base
    T = np.array([P[0] if par[i] < 0 else T0[i] for i in range(len(par))])
    Q = np.array([mq(R[i] if par[i] < 0 else R[par[i]].T @ R[i]) for i in range(len(par))])
    return T, Q, R, P

LEAN = float(os.environ.get('LEAN', '0'))
CURL_FWD = os.environ.get('CURL_FWD', '0') == '1'
CURL_IN = float(os.environ.get('CURL_IN', '0.3'))
CURL_MIX = float(os.environ.get('CURL_MIX', '1'))
CURL_TO_LEFT = os.environ.get('CURL_TO_LEFT', '0') == '1'
ELB_IN = float(os.environ.get('ELB_IN', '0.075'))
KNEE_OUT = float(os.environ.get('KNEE_OUT', '0.25'))
HIP_DROP = float(os.environ.get('HIP_DROP', '0'))
HINGE = float(os.environ.get('HINGE', '0'))
ELB_BACK = float(os.environ.get('ELB_BACK', '0.08'))
SPREAD_LEGS = float(os.environ.get('SPREAD_LEGS', '0'))      # extra forward lean through the spine, on top of the sitting pose
UPRIGHT = float(os.environ.get('UPRIGHT', '0'))   # straighten the upper back (and lift the head) by this much
DROP = float(os.environ.get('DROP', '0'))         # roll the right shoulder down toward the knee
def spine_over():
    o = {}
    for n, f in (('Spine', 0.3), ('Spine1', 0.35), ('Spine2', 0.35)):
        o[n] = (lambda f: lambda R, P, i, base: rot([1,0,0], LEAN*f) @ base)(f)
    for n, f in (('Spine1', 0.4), ('Spine2', 0.6), ('Neck', 0.5), ('Head', 0.5)):
        prev = o.get(n)
        o[n] = (lambda f, prev: lambda R, P, i, base: rot([1,0,0], -UPRIGHT*f) @ (prev(R, P, i, base) if prev else base))(f, prev)
    o['RightShoulder'] = lambda R, P, i, base: rot([0,0,1], DROP) @ base
    if HINGE: o['Hips'] = lambda R, P, i, base: rot([1,0,0], HINGE) @ base
    if SPREAD_LEGS > 0:
        for side, sx in (('Left', 1), ('Right', -1)):
            up_, kn, ft = I[side+'UpLeg'], I[side+'Leg'], I[side+'Foot']
            hip, knee0, ank0 = BASEP[up_], BASEP[kn], BASEP[ft]
            ank = ank0 + np.array([sx*SPREAD_LEGS, 0, 0])
            kn_new = ik(hip, ank, np.linalg.norm(knee0-hip), np.linalg.norm(ank0-knee0), (knee0 - (hip+ank0)/2) + np.array([sx*KNEE_OUT,0,0]))
            def aim_to(target_fn):
                return lambda R, P, i, base: fromto(base @ (world[i][:3,:3].T @ (world[[j for j in range(len(par)) if par[j]==i][0]][:3,3]-world[i][:3,3])), target_fn(P) - P[i]) @ base
            o[side+'UpLeg'] = aim_to(lambda P, k=kn_new: k)
            o[side+'Leg'] = aim_to(lambda P, a=ank: a)
            o[side+'Foot'] = (lambda sx, f0: lambda R, P, i, base: rot([0,1,0], sx*12) @ f0)(sx, BASER[ft])
    return o
_, _, BASER, BASEP = solve({})
def elbow_spot(R, P):
    kr = P[I['RightLeg']]; hr = P[I['RightUpLeg']]
    along = unit(kr - hr); inward = np.array([1.0,0,0]); inward = unit(inward - np.dot(inward,along)*along)
    S = P[I['RightArm']]; la = LEN(I['RightArm'], I['RightForeArm']); best = None
    for back in np.arange(ELB_BACK, ELB_BACK+0.005, 0.005):
        spot = kr - along*back + inward*ELB_IN + np.array([0, 0.045, 0])
        e = abs(np.linalg.norm(spot - S) - la)
        if best is None or e < best[0]: best = (e, spot, back)
    return best[1], best[0], best[2]

# the mocap right curl: one rep, from the arm hanging to fully curled and back
ua, fa, hd = I['RightArm'], I['RightForeArm'], I['RightHand']
def bend(f):
    W = Wm[f]; u = W[fa][:3,3]-W[ua][:3,3]; v = W[hd][:3,3]-W[fa][:3,3]
    return np.degrees(np.arccos(np.clip(np.dot(u,v)/np.linalg.norm(u)/np.linalg.norm(v), -1, 1)))
bends = np.array([bend(f) for f in range(len(Tm))])
peak = int(np.argmax(bends[:90])); start = int(np.argmin(bends[:peak+1]))
end = next(f for f in range(peak, len(bends)) if bends[f] <= bends[start] + 4)
MIN_BEND = float(os.environ.get('MIN_BEND', '30'))
SRC = [f for f in range(start, end+1) if bends[f] >= MIN_BEND]
Ru0 = Wm[start][ua][:3,:3]
u_loc = Ru0.T @ unit(Wm[start][fa][:3,3] - Wm[start][ua][:3,3])
c_loc = Wm[peak][ua][:3,:3].T @ unit(Wm[peak][hd][:3,3] - Wm[peak][fa][:3,3])
SWING = float(os.environ.get('SWING', '15'))
SWING_BOTTOM = float(os.environ.get('SWING_BOTTOM', '0'))
CHAIN = [n.replace('mixamorig_','') for n in names if n.replace('mixamorig_','').startswith('RightHand') or n.endswith('RightForeArm')]

def pose(f):
    o = spine_over()
    _, _, R, P = solve(o)
    E, err, back = elbow_spot(R, P); S = P[ua]; up_dir = unit(E - S)
    chest = R[I['Spine2']] @ world[I['Spine2']][:3,:3].T @ np.array([0,0,1.0])
    ant = unit(chest - np.dot(chest, up_dir)*up_dir)
    if CURL_FWD:
        # rises forward and up in front of his chest, angled a little in toward his middle
        to = np.array([CURL_IN, 0, 1.0]); ant = unit(to - np.dot(to, up_dir)*up_dir)
    elif CURL_TO_LEFT:
        # traditional form: the curl rises from between his feet toward his opposite (left) shoulder
        to = P[I['LeftArm']] - E; to = unit(to - np.dot(to, up_dir)*up_dir)
        ant = unit(to*CURL_MIX + ant*(1-CURL_MIX))
    u_w = Ru0 @ u_loc; c_w = Ru0 @ c_loc; c_w = unit(c_w - np.dot(c_w, u_w)*u_w)
    prog = np.clip((bends[f]-bends[start])/(bends[peak]-bends[start]), 0, 1)
    sw = SWING_BOTTOM + (SWING - SWING_BOTTOM)*prog       # straight at the bottom, turning toward his shoulder near the top
    G = rot(up_dir, sw) @ frame(up_dir, ant) @ frame(u_w, c_w).T
    o['RightArm'] = lambda R, P, i, base: G @ Ru0
    for n in CHAIN:
        o[n] = (lambda q: lambda R, P, i, base: R[par[i]] @ qm(q))(Qm[f][I[n]])
    # left hand flat on top of the left thigh, just behind the knee
    kl = P[I['LeftLeg']]; hl = P[I['LeftUpLeg']]; fwd = unit(kl - hl)
    target = kl - fwd*0.10 + np.array([0, 0.085, 0])
    SL = P[I['LeftArm']]
    EL = ik(SL, target, LEN(I['LeftArm'],I['LeftForeArm']), LEN(I['LeftForeArm'],I['LeftHand']), np.array([1.0,0.3,-0.5]))
    def aim(to):
        return lambda R, P, i, base: fromto(base @ (world[i][:3,:3].T @ (world[[j for j in range(len(par)) if par[j]==i][0]][:3,3]-world[i][:3,3])), to - P[i]) @ base
    o['LeftArm'] = aim(EL); o['LeftForeArm'] = aim(target)
    hand_b = world[I['LeftHand']][:3,:3]; fing_b = unit(world[I['LeftHandMiddle1']][:3,3] - world[I['LeftHand']][:3,3])
    palm_b = np.array([-1.0, 0, 0]) if False else unit(np.cross(fing_b, world[I['LeftHandIndex1']][:3,3]-world[I['LeftHandPinky1']][:3,3]))
    o['LeftHand'] = lambda R, P, i, base: frame(fwd + np.array([0,-0.35,0]), [0,-1.0,0]) @ frame(fing_b, palm_b).T @ hand_b
    T, Q, R, P = solve(o)
    return T, Q, err

if __name__ == '__main__':
    for lean in (0, 10, 20, 30):
        LEAN = lean; _,_,err = pose(SRC[0]); print('lean +%d: elbow misses the thigh by %.3f m' % (lean, err))

def build():
    global Ts, Qs, NF
    Ts = []; Qs = []
    for f in SRC:
        T, Q, _ = pose(f); Ts.append(T); Qs.append(Q)
    Ts = np.array(Ts); Qs = np.array(Qs)
    for k in range(1, len(Qs)):
        fl = (Qs[k]*Qs[k-1]).sum(1) < 0; Qs[k][fl] *= -1
    NF = len(Ts)
LEAN = float(os.environ.get('LEAN', '18'))
build()
dom = np.array([n.replace('mixamorig_','') for n in np.array(names)[ds['ji'][:,0]]])
P0 = skin(Ts[0], Qs[0], par, world, ds['V'], ds['ji'], ds['jw'])
seat = np.isin(dom, ['Hips','LeftUpLeg','RightUpLeg'])
# his cheeks, not the front of the shorts hanging between his legs: off-centre, and behind the front of his hips
cheeks = seat & (np.abs(P0[:,0]) > 0.05) & (P0[:,2] < P0[I['Hips']][2] + 0.06) if False else seat & (np.abs(P0[:,0]) > 0.05) & (P0[:,2] < skin(Ts[0], Qs[0], par, world, ds['V'], ds['ji'], ds['jw'])[:,2].min() + 1)
hip_z = fk(Ts[0], Qs[0], par)[I['Hips']][2,3]
cheeks = seat & (np.abs(P0[:,0]) > 0.05) & (P0[:,2] < hip_z + 0.06)
k = P0[cheeks][:,1].argmin(); seat_y = P0[cheeks][k,1]; seat_z = hip_z + 0.06
# bench: pad top at his seat, running back from just in front of his seat
FB = load_glb('/mnt/user-data/uploads/Meshy_AI_Flat_Bench_Remesh_10k_20261219_texture_remesh_tri.glb')
Vb = FB['V'].copy(); Vb[:,1] -= Vb[:,1].min(); Vb *= seat_y / Vb[:,1].max()
Rb_ = np.array([[0,0,-1],[0,1,0],[1,0,0.0]]); Vb = Vb @ Rb_.T
Vb[:,2] += (seat_z + 0.04) - Vb[:,2].max(); Vb[:,0] -= (Vb[:,0].max()+Vb[:,0].min())/2
bench = dict(V=Vb, pvi=FB['pvi'], N=FB['N'] @ Rb_.T, UV=FB['UV'], tex=FB['tex'])
# hex dumbbell fitted into the mocap fist
DB = load_glb('/mnt/user-data/uploads/3d913237-Meshy_AI_Hexagonal_Dumbbell_Remesh_20261219_texture_remesh_tri.glb')
def fist_hex(f0, length):
    fingers = [I['RightHand%s%d'%(n,k)] for n in ('Index','Middle','Ring','Pinky') for k in (1,2,3)]
    Pm = skin(Tm[f0], Qm[f0], par, world, ds['V'], ds['ji'], ds['jw'])
    pts = Pm[np.isin(ds['ji'][:,0], fingers)]; c = pts.mean(0); axis = np.linalg.svd(pts-c)[2][0]
    toBind = world[hd] @ np.linalg.inv(Wm[f0][hd]); cb = (toBind @ np.r_[c,1])[:3]; a = unit(toBind[:3,:3] @ axis)
    tmp = np.array([0,0,1.0]) if abs(a[2]) < 0.9 else np.array([1.0,0,0]); u = unit(np.cross(a,tmp)); w = np.cross(a,u)
    sc = length / np.ptp(DB['V'][:,0]); Rr = np.c_[a, u, w]
    return dict(V=(DB['V']-DB['V'].mean(0))*sc @ Rr.T + cb, pvi=DB['pvi'], N=DB['N'] @ Rr.T, UV=DB['UV'], tex=DB['tex'])
dbP = fist_hex(start, float(os.environ.get('DBL', '0.30')))
tris = ds['pvi'].reshape(-1,3)
def check():
    body = np.where(~np.array([n.startswith('RightHand') or n == 'RightForeArm' for n in dom]))[0]
    btree = cKDTree(bench['V']); deep = (0, None, ''); bmin = 9; butt_gap = []
    for f in range(NF):
        P = skin(Ts[f], Qs[f], par, world, ds['V'], ds['ji'], ds['jw'])
        Nv = np.zeros_like(P); fn = np.cross(P[tris[:,1]]-P[tris[:,0]], P[tris[:,2]]-P[tris[:,0]])
        for k in range(3): np.add.at(Nv, tris[:,k], fn)
        Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
        M = fk(Ts[f], Qs[f], par)[hd] @ np.linalg.inv(world[hd]); Dw = (np.c_[dbP['V'], np.ones(len(dbP['V']))] @ M.T)[:,:3]
        dist, ii = cKDTree(P[body]).query(Dw); j = body[ii]; dep = -((Dw - P[j]) * Nv[j]).sum(1); dep[dist > 0.03] = 0
        if dep.max() > deep[0]: deep = (dep.max(), f, dom[j[dep.argmax()]])
        bmin = min(bmin, btree.query(Dw)[0].min())
        butt_gap.append(P[cheeks][:,1].min() - seat_y)
    print('dumbbell deepest inside body %.3f m (frame %s, %s); closest to bench %.3f m; seat gap %.3f..%.3f m' % (deep + (bmin, min(butt_gap), max(butt_gap))))

def ease(step=3.0, max_deg=70):
    """Stop the curl short wherever the dumbbell would touch his body (open the elbow), smoothed over time."""
    from adjust import set_world_rot
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    body = np.where(~np.array([n.startswith('RightHand') or n == 'RightForeArm' for n in dom]))[0]
    def depth(f):
        P = skin(Ts[f], Qs[f], par, world, ds['V'], ds['ji'], ds['jw'])
        Nv = np.zeros_like(P); fn = np.cross(P[tris[:,1]]-P[tris[:,0]], P[tris[:,2]]-P[tris[:,0]])
        for k in range(3): np.add.at(Nv, tris[:,k], fn)
        Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
        M = fk(Ts[f], Qs[f], par)[hd] @ np.linalg.inv(world[hd]); Dw = (np.c_[dbP['V'], np.ones(len(dbP['V']))] @ M.T)[:,:3]
        dist, ii = cKDTree(P[body]).query(Dw); j = body[ii]; dep = -((Dw - P[j]) * Nv[j]).sum(1); dep[dist > 0.03] = 0
        return max(dep.max(), 0.01 - dist.min())
    def open_elbow(f, deg):
        W = fk(Ts[f], Qs[f], par); u = W[fa][:3,3]-W[ua][:3,3]; v = W[hd][:3,3]-W[fa][:3,3]; ax = unit(np.cross(u, v))
        set_world_rot(Ts[f], Qs[f], par, fa, rot(ax, -deg) @ W[fa][:3,:3])
    need = np.zeros(NF); T0_, Q0_ = Ts.copy(), Qs.copy()
    for f in range(NF):
        if depth(f) <= 0: continue
        deg = 0
        while deg < max_deg:
            deg += step; Ts[f], Qs[f] = T0_[f].copy(), Q0_[f].copy(); open_elbow(f, deg)
            if depth(f) <= 0: break
        need[f] = deg
    Ts[:], Qs[:] = T0_, Q0_
    sm = gaussian_filter1d(maximum_filter1d(need*1.15 + (need > 0)*3, 7), 2) if need.any() else need
    for f in range(NF):
        if sm[f] > 0.05: open_elbow(f, sm[f])
    print('stopped the curl short on %d of %d frames, by up to %.0f deg' % ((sm > 0.05).sum(), NF, sm.max()))
