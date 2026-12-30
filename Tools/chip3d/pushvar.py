"""Push-up variations from Mixamo's Push Up (pushup2.py's clean-up: hands pinned flat, feet planted).
KIND = closegrip (hands under his chest, a little narrower than shoulders, elbows tucked back along his sides)
| knee (knees on the floor, shins up, the body pivoting about the knees instead of the toes)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface, lift
from adjust import fix, plant, fk, skin, set_world_rot, mq, qm
from lift import unit, smooth
KIND = os.environ.get('KIND', 'closegrip')
d = rigio.load('/mnt/user-data/uploads/af232eda-Push_Up.fbx')
d = surface.restore(d, '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb')
par, names, world = d['par'], d['short'], d['world']
I = {n.replace('mixamorig_',''): i for i, n in enumerate(names)}; d['I'] = I
cache = '/home/claude/fbx/pushup2.npz'
if os.path.exists(cache):
    z = np.load(cache); T, Q = z['T'].copy(), z['Q'].copy()
else:
    T, Q = d['T'].copy(), d['Q'].copy()
    for f in range(1, len(Q)):
        fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
    T, Q = fix(T, Q, par, world, d['V'], d['ji'], d['jw'], names)
    T, Q = plant(T, Q, par, world, d['V'], d['ji'], d['jw'], names)
    np.savez(cache, T=T, Q=Q)
NF = len(T)
props = []; bells = []
up = np.array([0, 1.0, 0]); fwd = np.array([0, 0, 1.0]); lat = np.array([1.0, 0, 0])
from adjust import fromto
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
W0 = fk(T[0], Q[0], par)
hands = {sd: (W0[I[sd+'Hand']][:3,3].copy(), W0[I[sd+'Hand']][:3,:3].copy()) for sd in ('Left', 'Right')}
dom = np.array([n.replace('mixamorig_','') for n in np.array(names)[d['ji'][:,0]]])
HANDV = {sd: np.array([n.startswith(sd+'Hand') for n in dom]) for sd in ('Left', 'Right')}
if KIND == 'closegrip':
    NARROW = float(os.environ.get('NARROW', '0.15' if KIND == 'closegrip' else '0.17'))     # metres each hand moves in (incline: onto the seat)
    mid = (hands['Left'][0] + hands['Right'][0])/2
    for f in range(NF):
        for sd, sx in (('Left', 1), ('Right', -1)):
            p, R = hands[sd]
            tgt = p - lat*sx*NARROW - fwd*0.03
            if KIND == 'incline': tgt[0] = sx*0.14                    # both hands on the seat edge, near its corners
            for _ in range(3):
                lift.reach(d, T[f], Q[f], sd, tgt, -fwd*1.0 + up*0.5 + lat*sx*0.15)      # elbows back along his sides
                set_world_rot(T[f], Q[f], par, I[sd+'Hand'], R)
                Pq = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[HANDV[sd]]
                if Pq[:,1].min() > -0.003: break
                tgt = tgt + up*(-Pq[:,1].min() + 0.002)
if KIND in ('incline', 'decline'):
    # the whole push-up turned about his toes (incline: hands up on the chair seat) or about his hands (decline:
    # feet up on the seat). Both pivots are fixed in the recording, so one turn for every frame keeps them planted.
    W0 = fk(T[0], Q[0], par)
    toes = (W0[I['LeftToeBase']][:3,3] + W0[I['RightToeBase']][:3,3])/2
    P0 = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    footv = np.array([n.startswith(('LeftToe', 'RightToe', 'LeftFoot', 'RightFoot')) for n in dom])
    tipz = P0[footv][:,2].min()                                             # the toe tips (he faces +z)
    handv = HANDV['Left'] | HANDV['Right']
    if KIND == 'incline':
        piv = np.array([0, 0.0, tipz])
    else:
        piv = np.array([0, 0.0, (hands['Left'][0][2] + hands['Right'][0][2])/2])
    T0s, Q0s = T.copy(), Q.copy()
    def turned(f, th):
        T[f] = T0s[f].copy(); Q[f] = Q0s[f].copy(); R = rot(lat, th)
        T[f][0] = piv + R @ (T[f][0] - piv); Q[f][0] = mq(R @ qm(Q[f][0]))
        if KIND == 'incline':
            for sd in ('Left', 'Right'): set_world_rot(T[f], Q[f], par, I[sd+'Hand'], hands[sd][1])
    # turn until his palms rest on the seat (incline) or the soles of his toes are at seat height (decline)
    lo, hi = 0.0, 40.0
    sg = -1 if KIND == 'incline' else 1          # turning about +x by a positive angle lowers his head end
    for _ in range(20):
        m = (lo + hi)/2; turned(0, -sg*m if False else sg*m)
        P = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
        h = P[handv][:,1].min() if KIND == 'incline' else P[footv][:,1].min()
        if h < lift.CHAIR_SEAT: lo = m
        else: hi = m
    TH = sg*(lo + hi)/2
    print('turned %.1f deg' % TH)
    for f in range(NF): turned(f, TH)
    if KIND == 'decline':
        # head-down, his face would reach the floor at the bottom: lift his chest by turning about his toes,
        # and the arms re-reach the planted hands (they straighten a touch)
        W0d = fk(T[0], Q[0], par); P0d = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
        tp = np.array([0, P0d[footv][:,1].min(), P0d[footv][:,2].min()])
        planted = {sd: (W0d[I[sd+'Hand']][:3,3].copy(), W0d[I[sd+'Hand']][:3,:3].copy()) for sd in ('Left', 'Right')}
        other = ~(handv | footv | np.array([('ForeArm' in n) for n in dom]))
        miss = 0
        for f in range(NF):
            for _ in range(6):
                P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw']); low = P[other][:,1].min()
                if low > 0.012: break
                cz = P[other][np.argmin(P[other][:,1])]; L = np.linalg.norm((cz - tp)[[1, 2]])
                R = rot(lat, -np.degrees((0.02 - low)/L))
                T[f][0] = tp + R @ (T[f][0] - tp); Q[f][0] = mq(R @ qm(Q[f][0]))
                for sd, sx in (('Left', 1), ('Right', -1)):
                    lift.reach(d, T[f], Q[f], sd, planted[sd][0], -fwd*0.2 + up*0.6 + lat*sx*1.0)
                    set_world_rot(T[f], Q[f], par, I[sd+'Hand'], planted[sd][1])
            W = fk(T[f], Q[f], par); miss = max(miss, max(np.linalg.norm(W[I[sd+'Hand']][:3,3] - planted[sd][0]) for sd in ('Left', 'Right')))
        print('hands stay planted within %.3f m' % miss)
    Wt = fk(T[0], Q[0], par); Pt = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw'])
    if KIND == 'incline':
        edge = Pt[handv][:,2].min() - 0.015                            # heels of his hands just in from the seat edge
        # the flat bench across in front of him (pad running side to side), hands on its near edge
        b = lift.bench(lift.CHAIR_SEAT, -0.6, 0.6, across=True, z=0.0); V = b['V']
        top = V[V[:,1] > V[:,1].max() - 0.01]
        b['V'] = V + [0, 0, edge - top[:,2].min()]; props = [b]
    else:
        edge = Pt[footv][:,2].max() + 0.03                             # toes resting just in from the seat edge
        props = [lift.chair(z=edge, yaw=0)]
elif KIND == "knee":
    KNEEV = {sd: np.array([n in (sd+'Leg', sd+'UpLeg') for n in dom]) for sd in ('Left', 'Right')}   # knee and lower thigh
    lu = np.linalg.norm(world[I['LeftLeg']][:3,3]-world[I['LeftUpLeg']][:3,3])
    SHIN_DEG = float(os.environ.get('SHIN_DEG', '55'))   # shins raised this far off the floor
    T0s, Q0s = T.copy(), Q.copy()
    def pose(f, th):
        T[f] = T0s[f]; Q[f] = Q0s[f].copy(); T[f] = T0s[f].copy()
        Wf = fk(T[f], Q[f], par); piv = (Wf[I['LeftHand']][:3,3] + Wf[I['RightHand']][:3,3])/2
        R = rot(lat, th)
        T[f][0] = piv + R @ (T[f][0] - piv); Q[f][0] = mq(R @ qm(Q[f][0]))
        for sd in ('Left', 'Right'): set_world_rot(T[f], Q[f], par, I[sd+'Hand'], hands[sd][1])
        W = fk(T[f], Q[f], par)
        for sd in ('Left', 'Right'):
            k = W[I[sd+'Leg']]; shin = W[I[sd+'Foot']][:3,3] - k[:3,3]
            want = unit(-fwd*np.cos(np.radians(SHIN_DEG)) + up*np.sin(np.radians(SHIN_DEG)))
            Rf = W[I[sd+'Foot']][:3,:3]; Rk = fromto(shin, want)
            set_world_rot(T[f], Q[f], par, I[sd+'Leg'], Rk @ k[:3,:3])
            set_world_rot(T[f], Q[f], par, I[sd+'Foot'], Rk @ Rf)
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        return min(P[KNEEV[sd]][:,1].min() for sd in ('Left', 'Right'))
    # which way of turning about his hands lowers his knees
    SG = 1 if pose(0, 5) < pose(0, 0) else -1
    TH = []
    for f in range(NF):
        lo, hi = -30.0, 60.0                   # bisect: knees just touching the floor (turning by +SG lowers them)
        for _ in range(18):
            m = (lo + hi)/2
            if pose(f, SG*m) > 0.004: lo = m
            else: hi = m
        TH.append((lo + hi)/2)
    TH = np.convolve(np.r_[TH[:2], TH, TH[-2:]], np.ones(5)/5, 'valid')   # smooth frame to frame
    for f in range(NF): pose(f, SG*TH[f])
    print('tilt per frame %.1f..%.1f deg' % (min(TH), max(TH)))
    # where his chest would go into the floor, pivot about his knees to lift it, and the arms re-reach the hands
    BODYV = ~np.array([('Hand' in n) or ('ForeArm' in n) for n in dom])
    lifted = 0
    for f in range(NF if os.environ.get('LIFT', '0') == '1' else 0):
        for _ in range(4):
            P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw']); low = P[BODYV][:,1].min()
            if low > 0.010: break
            W = fk(T[f], Q[f], par); kp = (W[I['LeftLeg']][:3,3] + W[I['RightLeg']][:3,3])/2
            cz = P[BODYV][np.argmin(P[BODYV][:,1])]; L = np.linalg.norm((cz - kp)[[1, 2]])
            ph = np.degrees(np.arcsin(min(0.5, (0.014 - low)/L)))
            R = rot(lat, ph)
            if (R @ (cz - kp))[1] < (cz - kp)[1]: R = rot(lat, -ph)
            T[f][0] = kp + R @ (T[f][0] - kp); Q[f][0] = mq(R @ qm(Q[f][0]))
            for sd, sx in (('Left', 1), ('Right', -1)):
                lift.reach(d, T[f], Q[f], sd, hands[sd][0], -fwd*0.3 + up*0.6 + lat*sx*1.0)
                set_world_rot(T[f], Q[f], par, I[sd+'Hand'], hands[sd][1])
            lifted += 1
    print('chest lifted off the floor in %d steps' % lifted)
if __name__ == '__main__':
    W = fk(T[0], Q[0], par)
    P_ = skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); print('lowest body', np.round(P_[:,1].min(),3))
    for n in ('Hips', 'Head', 'LeftHand', 'RightHand', 'LeftFoot', 'LeftLeg', 'LeftArm', 'LeftForeArm'):
        print(n, np.round(W[I[n]][:3,3], 3))
    hy = [fk(T[f], Q[f], par)[I['Hips']][1,3] for f in range(NF)]
    print('NF', NF, 'hips y min/max', np.round(min(hy),3), np.round(max(hy),3), 'low frame', int(np.argmin(hy)))
    lift.view(d, T, Q, props, (int(np.argmin(hy)), int(np.argmax(hy))), ([[2.4,0.8,0.4],[0,0.3,0.2]], [[0.8,1.0,2.2],[0,0.3,0.2]]), 'pv.png', W=280, H=200)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, props); print('written', NF, 'frames')
