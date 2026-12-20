import sys, io, numpy as np
sys.path.insert(0,'.')
import rigio
from adjust import skin, fk
import os, surface
d = rigio.load(os.environ.get('CURL_FBX', '/mnt/user-data/uploads/184dceed-Bicep_Curl.fbx'))
if os.environ.get('MESHY_GLB', '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'):
    d = surface.restore(d, os.environ.get('MESHY_GLB', '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'))
par, names, world = d['par'], d['short'], d['world']
I = {n.replace('mixamorig_',''): i for i, n in enumerate(names)}
T, Q = d['T'].copy(), d['Q'].copy()
for f in range(1, len(Q)):
    fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
from adjust import set_world_rot
def rz(deg):
    a=np.radians(deg); return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
SPREAD = float(__import__('os').environ.get('SPREAD', '10'))
T0, Q0 = T.copy(), Q.copy()
for f in range(len(T)):
    # carry the dumbbells slightly out from his thighs: swing each upper arm out about his front axis
    for side, sgn in (('Left', 1), ('Right', -1)):
        i = I[side+'Arm']; W = fk(T[f], Q[f], par)
        set_world_rot(T[f], Q[f], par, i, rz(sgn*SPREAD) @ W[i][:3,:3])
dom = np.array([n.replace('mixamorig_','') for n in np.array(names)[d['ji'][:,0]]])
_src=open("curl.py").read(); exec(_src[_src.index("def cyl("):_src.index("GRIP =")])
R_PLATE, W_PLATE, HALF = 0.05, 0.04, 0.105

def dumbbell_for(side, f=0):
    h = I[side+'Hand']
    fingers = [I[side+'Hand%s%d'%(n,k)] for n in ('Index','Middle','Ring','Pinky') for k in (1,2,3) if side+'Hand%s%d'%(n,k) in I]
    P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
    sel = np.isin(d['ji'][:,0], fingers)
    pts = P[sel]; c = pts.mean(0)
    axis = np.linalg.svd(pts-c)[2][0]            # the curled fingers line up across the palm
    Wh = fk(T[f], Q[f], par)[h]
    # into the hand's frame at this moment, then into bind space (rigidly bound to the hand bone)
    toBind = world[h] @ np.linalg.inv(Wh)
    cb = (toBind @ np.r_[c,1])[:3]; ab = toBind[:3,:3] @ axis
    a = ab/np.linalg.norm(ab); tmp = np.array([0,0,1.0]) if abs(a[2])<0.9 else np.array([1.0,0,0])
    u = np.cross(a,tmp); u/=np.linalg.norm(u); w = np.cross(a,u)
    M = np.c_[u, a, w]
    # the Meshy hex dumbbell: its handle runs along its own x axis; scale it to about 30 cm long
    sc = DB_LENGTH / np.ptp(DB['V'][:,0])
    R = np.c_[a, u, w]                    # model x -> across the fist, y/z -> around it
    V = (DB['V'] - DB['V'].mean(0)) * sc @ R.T + cb
    N = DB['N'] @ R.T
    return dict(V=V, pvi=DB['pvi'], N=N, UV=DB['UV'], tex=DB['tex']), h
from glbmesh import load_glb
DB = load_glb('/mnt/user-data/uploads/3d913237-Meshy_AI_Hexagonal_Dumbbell_Remesh_20261219_texture_remesh_tri.glb')
DB_LENGTH = float(__import__('os').environ.get('DB_LENGTH', '0.30'))
bells = [dumbbell_for('Right'), dumbbell_for('Left')]

def check():
    body_ok = ~np.array([('Hand' in n) or ('ForeArm' in n) for n in dom])
    worst = (9, None, '')
    for f in range(0, len(T), 3):
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        W = fk(T[f], Q[f], par)
        for db, h in bells:
            M = W[h] @ np.linalg.inv(world[h])
            Dw = (np.c_[db['V'], np.ones(len(db['V']))] @ M.T)[:,:3]
            from scipy.spatial import cKDTree
            tree = cKDTree(P[body_ok]); dist, idx = tree.query(Dw)
            k = dist.argmin()
            if dist[k] < worst[0]: worst = (dist[k], f, dom[body_ok][idx[k]])
    return worst
if __name__ == '__main__':
    print('closest plate to body: %.3f m at frame %s (%s)' % check())

def penetration(stride=3):
    """How far any dumbbell point sits inside his body (using the body surface's outward normals)."""
    from scipy.spatial import cKDTree
    body_ok = ~np.array([('Hand' in n) or ('ForeArm' in n) for n in dom])
    tris = d['pvi'].reshape(-1,3); worst = (0, None, '')
    for f in range(0, len(T), stride):
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        Nv = np.zeros_like(P); fn = np.cross(P[tris[:,1]]-P[tris[:,0]], P[tris[:,2]]-P[tris[:,0]])
        for k in range(3): np.add.at(Nv, tris[:,k], fn)
        Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
        idx_ok = np.where(body_ok)[0]; tree = cKDTree(P[idx_ok])
        W = fk(T[f], Q[f], par)
        for db, h in bells:
            M = W[h] @ np.linalg.inv(world[h]); Dw = (np.c_[db['V'], np.ones(len(db['V']))] @ M.T)[:,:3]
            dist, ii = tree.query(Dw); j = idx_ok[ii]
            depth = -((Dw - P[j]) * Nv[j]).sum(1)
            depth[dist > 0.03] = 0
            k = depth.argmax()
            if depth[k] > worst[0]: worst = (depth[k], f, dom[j[k]])
    return worst

def ease_tops(max_deg=40, step=2.0, ok=0.004):
    """Open the elbow a little wherever the dumbbell would sink into his chest; smooth the change over time."""
    from scipy.spatial import cKDTree
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    body_ok = ~np.array([('Hand' in n) or ('ForeArm' in n) or (n.endswith('Arm')) for n in dom])
    tris = d['pvi'].reshape(-1,3)
    def depth_of(f, side_idx):
        db, h = bells[side_idx]
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        Nv = np.zeros_like(P); fn = np.cross(P[tris[:,1]]-P[tris[:,0]], P[tris[:,2]]-P[tris[:,0]])
        for k in range(3): np.add.at(Nv, tris[:,k], fn)
        Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
        idx_ok = np.where(body_ok)[0]; dist, ii = cKDTree(P[idx_ok]).query(
            (np.c_[db['V'], np.ones(len(db['V']))] @ (fk(T[f], Q[f], par)[h] @ np.linalg.inv(world[h])).T)[:,:3])
        j = idx_ok[ii]; Dw = (np.c_[db['V'], np.ones(len(db['V']))] @ (fk(T[f], Q[f], par)[h] @ np.linalg.inv(world[h])).T)[:,:3]
        dep = -((Dw - P[j]) * Nv[j]).sum(1); dep[dist > 0.03] = 0
        return dep.max()
    def open_elbow(f, side, deg):
        a, b, h = I[side+'Arm'], I[side+'ForeArm'], I[side+'Hand']
        W = fk(T[f], Q[f], par)
        u = W[b][:3,3]-W[a][:3,3]; v = W[h][:3,3]-W[b][:3,3]
        ax = np.cross(u, v); ax /= np.linalg.norm(ax)+1e-12
        t = -np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
        Rk = np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
        set_world_rot(T[f], Q[f], par, b, Rk @ W[b][:3,:3])
    for si, side in enumerate(('Right', 'Left')):
        need = np.zeros(len(T))
        T_keep, Q_keep = T.copy(), Q.copy()
        for f in range(len(T)):
            if depth_of(f, si) <= ok: continue
            deg = 0
            while deg < max_deg:
                deg += step; T[f], Q[f] = T_keep[f].copy(), Q_keep[f].copy(); open_elbow(f, side, deg)
                if depth_of(f, si) <= ok: break
            need[f] = deg
        T[:], Q[:] = T_keep, Q_keep
        smooth = gaussian_filter1d(maximum_filter1d(need * 1.2 + (need > 0) * 3, 11), 3) if need.any() else need
        for f in range(len(T)):
            if smooth[f] > 0.05: open_elbow(f, side, smooth[f])
        print(side, 'opened elbow on %d frames, up to %.0f deg' % ((smooth > 0.05).sum(), smooth.max()))
