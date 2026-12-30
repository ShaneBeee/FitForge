"""Resistance bands for the banded demos. A band is a flat closed strip that stretches between bones: each vertex is
skinned to one or two joints, and its bind position is the least-squares fit over every frame to where the band
should be (so the skinned band follows the path drawn here as closely as linear blend skinning allows).
BAND = pullup (band-assisted pull-up: looped over the bar between his hands, right foot standing in the bottom
of the loop) | bridge (banded glute bridge: a mini band around both thighs just above the knees)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
BAND = os.environ.get('BAND', 'pullup')
MAIN = "if __name__ == " + "'__main__':"
if BAND == 'pullup':
    os.environ['KIND'] = 'pullup'; src = open('/home/claude/fbx/pullup.py').read()
else:
    os.environ['KIND'] = 'bridge'; src = open('/home/claude/fbx/bridge.py').read()
exec(src.replace(MAIN, "if False:"))
import lift
from lift import unit
from adjust import fk, skin

BAND_RGB = (0.50, 0.40, 0.82)          # a purple band
WIDTH = 0.035 if BAND == 'pullup' else 0.045
THICK = 0.004

def ribbon(C, S):
    """C: (nf, n, 3) centre line of a closed loop, S: (nf, n, 3) width direction. Four vertices per section."""
    Tn = np.roll(C, -1, 1) - np.roll(C, 1, 1); Tn /= np.linalg.norm(Tn, axis=2, keepdims=True)
    S = S - Tn*np.sum(S*Tn, 2, keepdims=True); S /= np.linalg.norm(S, axis=2, keepdims=True)
    Nn = np.cross(Tn, S)
    off = [(+1, +1), (-1, +1), (-1, -1), (+1, -1)]
    V = np.stack([C + S*a*WIDTH/2 + Nn*b*THICK/2 for a, b in off], 2)       # (nf, n, 4, 3)
    n = C.shape[1]; tris = []
    for k in range(n):
        k2 = (k+1) % n
        for c in range(4):
            c2 = (c+1) % 4
            a0, a1, b0, b1 = k*4+c, k*4+c2, k2*4+c, k2*4+c2
            tris += [a0, b0, b1, a0, b1, a1]
    V = V.reshape(V.shape[0], -1, 3); tris = np.array(tris)
    t = tris.reshape(-1, 3); P = V[0]; fn = np.cross(P[t[:,1]]-P[t[:,0]], P[t[:,2]]-P[t[:,0]])
    sec = C[0][t[:,0]//4]; out = P[t].mean(1) - sec                 # from the centre line out to the face
    if np.sum(np.sum(fn*out, 1) > 0) < len(t)/2: t = t[:, [0, 2, 1]]   # faces wound to point outward
    return V, t.ravel()

def fit_bind(D, ji, jw, frames):
    """Bind positions p so that sum_i w_i M_i(f) p is as close as possible to D[f] over all frames."""
    nf, nv, _ = D.shape
    AtA = np.zeros((nv, 3, 3)); Atb = np.zeros((nv, 3))
    for f in frames:
        W = fk(T[f], Q[f], par); M = np.stack([W[j] @ np.linalg.inv(world[j]) for j in range(len(W))])
        A = np.einsum('vk,vkab->vab', jw, M[ji][:, :, :3, :3]); c = np.einsum('vk,vka->va', jw, M[ji][:, :, :3, 3])
        AtA += np.einsum('vba,vbc->vac', A, A); Atb += np.einsum('vba,vb->va', A, D[f] - c)
    return np.linalg.solve(AtA, Atb[..., None])[..., 0]

def normals(V, tris):
    t = tris.reshape(-1, 3); fn = np.cross(V[t[:,1]]-V[t[:,0]], V[t[:,2]]-V[t[:,0]])
    Nv = np.zeros_like(V)
    for c in range(3): np.add.at(Nv, t[:,c], fn)
    Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-12
    return Nv[tris]

up = np.array([0, 1.0, 0])
if BAND == 'pullup':
    from scipy.spatial import ConvexHull
    hL, hR, ft = I['LeftHand'], I['RightHand'], I['RightFoot']; toe = I['RightToeBase']
    R_BAR = 0.016
    P0 = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); W0_ = fk(T[0], Q[0], par)
    footv = np.isin(d['ji'][:,0], [ft, toe]); Pf = P0[footv]; a_ = W0_[ft][:3,3]; b_ = W0_[toe][:3,3]
    mid = a_ + (b_ - a_)*0.55                                            # under the arch, toward the ball of the foot
    sole_y = Pf[np.linalg.norm((Pf - mid)[:, [0, 2]], axis=1) < 0.035][:,1].min()
    foot_fwd0 = unit((b_ - a_)*[1, 0, 1]); lat0 = unit(np.cross(up, foot_fwd0))
    near = Pf[np.abs((Pf - mid) @ foot_fwd0) < 0.02]; half_w = np.abs((near - mid) @ lat0).max() + THICK
    toLocal = np.linalg.inv(W0_[ft])
    sole_c = (toLocal @ np.r_[mid[0], sole_y - THICK/2, mid[2], 1])[:3]
    G = 0.03                                                             # the two strands side by side below the hitch
    HY = bar_y - R_BAR - 0.02                                            # where the loop hangs from the hitch
    NT, NS, NB = 8, 30, 10
    C = []; S = []
    for f in range(NF):
        W = fk(T[f], Q[f], par); F = W[ft]
        sc = (F @ np.r_[sole_c, 1])[:3]
        flat = np.array([1.0, 0, 0]); ffwd = np.array([0, 0, 1.0])          # strands side by side, across under his foot
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        top = np.array([0.0, HY, bar_z + 0.005]); bot = sc + up*0.035 + ffwd*0.0
        xc = lambda y: np.interp(y, [bot[1], top[1]], [bot[0], top[0]])
        cor = P[(P[:,1] < top[1]) & (P[:,1] > bot[1]) & (np.abs(P[:,0] - xc(P[:,1])) < G/2 + WIDTH/2 + 0.02)]
        q = np.r_[[[top[2], top[1]], [bot[2], bot[1]]], cor[:, [2, 1]] + [THICK/2 + float(os.environ.get('GAP', '0.03')), 0]]
        h = list(ConvexHull(q).vertices)                                # counter-clockwise
        i0, i1 = h.index(0), h.index(1)
        ch1 = [h[(i0 + k) % len(h)] for k in range((i1 - i0) % len(h) + 1)]
        ch2 = [h[(i0 - k) % len(h)] for k in range((i0 - i1) % len(h) + 1)]
        chain = q[ch1] if q[ch1][:,0].mean() > q[ch2][:,0].mean() else q[ch2]   # the front side: in front of him
        seg = np.linalg.norm(np.diff(chain, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]
        u = np.linspace(0, cum[-1], NS + 2)[1:-1]
        zz = np.interp(u, cum, chain[:,0]); yy = np.interp(u, cum, chain[:,1]); tt = u/cum[-1]
        pts = []; sds = []
        def strand(sign, order):
            for k in order:
                t = tt[k]; off = (G/2*(1-t) + half_w*t)*sign
                c = np.array([xc(yy[k]), yy[k], zz[k]])
                c = c + (np.array([1.0, 0, 0])*(1-t) + flat*t)*off
                pts.append(c); sds.append(np.array([0, 0, 1.0])*(1-t) + ffwd*t)
        for k in range(NT):                     # the turn at the hitch, from one strand to the other
            a = np.pi*k/(NT-1)
            pts.append(top + np.array([-np.cos(a)*G/2, np.sin(a)*G/2, 0])); sds.append(np.array([0, 0, 1.0]))
        strand(+1, range(NS))
        for k in range(NB):                     # under his sole, side to side
            a = np.pi*k/(NB-1)
            pts.append(sc + np.cos(a)*flat*half_w + up*0.035*(1 - np.sin(a))); sds.append(ffwd)
        strand(-1, range(NS-1, -1, -1))
        C.append(pts); S.append(sds)
    C = np.array(C); S = np.array(S)
    ji_s = np.zeros((C.shape[1], 1), int); jw_s = np.ones((C.shape[1], 1))
    # the girth hitch: a short ring of band round the bar, between his hands
    ring = np.array([[0.0, bar_y + (R_BAR + THICK/2)*np.sin(a), bar_z + (R_BAR + THICK/2)*np.cos(a)] for a in np.linspace(0, 2*np.pi, 24, endpoint=False)])
    ringC = np.repeat(ring[None], 1, 0); ringS = np.tile([1.0, 0, 0], (1, len(ring), 1))
else:
    jL, jR = I['LeftUpLeg'], I['RightUpLeg']
    AT = float(os.environ.get('AT', '0.74'))
    NR = 72
    C = []; S = []; U = []
    P0 = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    legv = np.isin(d['ji'][:,0], [I['LeftUpLeg'], I['RightUpLeg']])          # thighs only, not his calves
    for f in range(NF):
        W = fk(T[f], Q[f], par)
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[legv]
        cs = {sd: W[I[sd+'UpLeg']][:3,3] + (W[I[sd+'Leg']][:3,3] - W[I[sd+'UpLeg']][:3,3])*AT for sd in ('Left', 'Right')}
        ax = unit((W[I['LeftLeg']][:3,3] - W[I['LeftUpLeg']][:3,3]) + (W[I['RightLeg']][:3,3] - W[I['RightUpLeg']][:3,3]))
        o = (cs['Left'] + cs['Right'])/2
        e = cs['Left'] - cs['Right']; e = unit(e - ax*np.dot(e, ax)); n2 = np.cross(ax, e)
        sl = P[(np.abs((P - o) @ ax) < WIDTH/2 + 0.004) & (np.linalg.norm(P - o, axis=1) < 0.2)]   # a thin slice through both thighs
        q = np.c_[(sl - o) @ e, (sl - o) @ n2]
        from scipy.spatial import ConvexHull
        H = q[ConvexHull(q).vertices]
        pts = []; us = []
        for k in range(NR):
            th = 2*np.pi*k/NR; dv = np.array([np.cos(th), np.sin(th)]); best = 0
            for i in range(len(H)):             # ray from the centre to the hull's edge
                a, b = H[i], H[(i+1) % len(H)]; M2 = np.c_[dv, a - b]
                if abs(np.linalg.det(M2)) < 1e-12: continue
                r, s_ = np.linalg.solve(M2, a)
                if r > 0 and -1e-9 <= s_ <= 1+1e-9: best = max(best, r)
            r = best + THICK/2 + float(os.environ.get('SNUG', '0.004'))
            pts.append(o + e*dv[0]*r + n2*dv[1]*r); us.append(dv[0]*r)
        C.append(pts); S.append([ax]*NR); U.append(us)
    C = np.array(C); S = np.array(S); U = np.array(U).mean(0)
    half = np.abs(U).max()*0.55
    wl = np.clip((U + half)/(2*half), 0, 1); wl = wl*wl*(3 - 2*wl)
    kL, kR = I['LeftLeg'], I['RightLeg']
    ji_s = np.array([[jL, jR, kL, kR]]*NR); jw_s = np.c_[wl, 1 - wl, wl, 1 - wl]*0.5

D, tris = ribbon(C, S)
ji = np.repeat(ji_s, 4, 0); jw = np.repeat(jw_s, 4, 0)
if True:
    # pick each section's bone weights from a small set of nearby bones to best follow the band's path
    import itertools
    if BAND == 'bridge':
        cand_j = [jL, jR, I['LeftLeg'], I['RightLeg'], I['Hips']]
    else:
        cand_j = [hL, ft, I['RightLeg'], I['RightUpLeg'], I['Hips'], I['Spine2'], I['LeftFoot'], I['Head'], I['LeftUpLeg'], I['LeftLeg'], I['RightForeArm'], I['LeftForeArm'], I['RightArm'], I['LeftArm'], I['Neck']]
    nj = len(cand_j)
    frs = list(range(0, NF, 3)); Ms = []
    for f in frs:
        W = fk(T[f], Q[f], par); Ms.append(np.stack([W[j] @ np.linalg.inv(world[j]) for j in cand_j]))
    Ms = np.array(Ms)                                                  # (nf, bones, 4, 4)
    nv = D.shape[1]; nsec = nv//4; Dsec = D[frs]
    def sec_err(Wsec):                                                 # Wsec: (nsec, bones) -> worst error per section
        Mw = np.einsum('sk,fkab->fsab', np.repeat(Wsec, 4, 0), Ms); A = Mw[..., :3, :3]; c = Mw[..., :3, 3]
        AtA = np.einsum('fvba,fvbc->vac', A, A); Atb = np.einsum('fvba,fvb->va', A, Dsec - c)
        p = np.linalg.solve(AtA, Atb[..., None])[..., 0]
        return np.linalg.norm(np.einsum('fvab,vb->fva', A, p) + c - Dsec, axis=2).max(0).reshape(-1, 4).max(1)
    # greedy: the best single bone for each section, then blend in other bones while it helps
    best = np.full(nsec, 9.0); bw = np.zeros((nsec, nj))
    for k in range(nj):
        w = np.zeros((nsec, nj)); w[:, k] = 1; e = sec_err(w); b = e < best; best[b] = e[b]; bw[b] = w[b]
    for rnd in range(4):
        for k in range(nj):
            for al in (0.15, 0.3, 0.5):
                w = bw*(1 - al); w[:, k] += al; e = sec_err(w); b = e < best - 1e-4; best[b] = e[b]; bw[b] = w[b]
    bw = (np.roll(bw, 1, 0) + 6*bw + np.roll(bw, -1, 0))/8
    # at most four bones per vertex (what RealityKit skins with), heaviest kept
    order = np.argsort(-bw, 1)[:, :4]; topw = np.take_along_axis(bw, order, 1); topw /= topw.sum(1, keepdims=True)
    ji = np.repeat(np.array(cand_j)[order], 4, 0); jw = np.repeat(topw, 4, 0)
FIT_FRAMES = list(range(0, NF, 2))
Vb = fit_bind(D, ji, jw, FIT_FRAMES)
band = dict(name='Band', V=Vb, pvi=tris, N=normals(Vb, tris), rgb=BAND_RGB, rough=0.7, metal=0, ji=ji, jw=jw)
err = max(np.linalg.norm(lift.world_extras(d, T[f], Q[f], [band])[0] - D[f], axis=1).max() for f in range(0, NF, 4))
print('band follows its path within %.4f m' % err)
if BAND == 'pullup':
    WIDTH_ = WIDTH; WIDTH = 0.05
    RV, Rt = ribbon(ringC, ringS); WIDTH = WIDTH_
    hitch = dict(name='BandHitch', V=RV[0], pvi=Rt, N=normals(RV[0], Rt), rgb=BAND_RGB, rough=0.7, metal=0)
    props = props + [band, hitch]
else:
    bells = [band]

if __name__ == '__main__':
    lift.check(d, T, Q, [band])
    if os.environ.get('VIEW'):
        if BAND == 'pullup':
            k = int(np.argmax(S_)) if 'S_' in globals() else NF//2
            lift.view(d, T, Q, props, (0, NF//4, NF//2), ([[2.6,1.4,0.6],[0,1.3,0]], [[0.9,1.5,2.8],[0,1.3,0]]), 'band.png', W=220, H=300)
        else:
            lift.view(d, T, Q, bells, (0, 36), ([[2.4,0.7,0.2],[0,0.25,0]], [[1.2,1.2,1.6],[0,0.25,0]], [[0.3,0.9,1.8],[0,0.25,0.3]]), 'band.png', W=280, H=200, fov=30)
    if os.environ.get('WRITE'):
        rigio.PAD_K = 4      # the band uses four bones per vertex, so every mesh in the file does (the stand-in body too)
        rigio.write(os.environ['WRITE'], d, T, Q, props if BAND == 'pullup' else bells, stub=True); print('written', NF, 'frames')
