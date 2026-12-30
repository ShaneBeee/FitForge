"""Standing dumbbell arm work on Mixamo's Idle (breathing, small sway; three reps per idle loop).
Arm targets are set in his chest frame at the first frame and follow his chest as he sways.
KIND = lateral | front | hammer | arnold | upright | overhead (two-hand overhead triceps extension)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit, smooth
from adjust import fk, set_world_rot
KIND = os.environ.get('KIND', 'lateral')
d, T, Q = lift.load('/mnt/user-data/uploads/07d8912a-Idle.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); REP = NF/3; T = T.copy(); Q = Q.copy()
def phase(f, offset=0.0):          # 0 = start of the rep, 1 = the top
    g = ((f + offset*REP) % REP) * 90/REP
    if g < 8: return 0.0
    if g < 32: return smooth((g-8)/24)
    if g < 40: return 1.0
    if g < 75: return 1 - smooth((g-40)/35)
    return 0.0
sp = I['Spine2']; W0 = fk(T[0], Q[0], par)
R0 = W0[sp][:3,:3] @ world[sp][:3,:3].T
up, fwd, lat = R0 @ [0, 1.0, 0], R0 @ [0, 0, 1.0], R0 @ [1.0, 0, 0]
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
def lengths(side):
    return (np.linalg.norm(world[I[side+'ForeArm']][:3,3]-world[I[side+'Arm']][:3,3]),
            np.linalg.norm(world[I[side+'Hand']][:3,3]-world[I[side+'ForeArm']][:3,3]))
SIDES = (('Left', 1), ('Right', -1))
S0 = {side: W0[I[side+'Arm']][:3,3] for side, _ in SIDES}

def plan(side, sx, s):
    """Wrist target, elbow pole and thumb direction (all in the first frame's space) at rep position s."""
    S = S0[side]; la, lb = lengths(side); L = la + lb; out = lat*sx
    hang = down = -up
    def arc(a_dir, deg):                 # from hanging straight down toward a_dir, by deg
        r = np.radians(deg); return unit(down*np.cos(r) + a_dir*np.sin(r))
    if KIND == 'lateral':
        # straight-ish arms raised out to the sides (a little forward, the shoulder's own plane), to shoulder height
        dirv = arc(unit(out + fwd*0.25), 84*s)
        target = S + dirv*L*0.94 + fwd*0.07*(1-s) + out*float(os.environ.get('OUTB', '0.09'))*(1-s)
        return target, -fwd*0.6 + up*0.8 + out*0.3, unit(fwd + up*0.15*s)
    if KIND == 'front':
        dirv = arc(unit(fwd - out*0.08), 88*s)
        target = S + dirv*L*0.95 + out*0.04*(1-s) + fwd*float(os.environ.get('FWDB', '0.12'))*(1-s)
        return target, out*0.8 + up*0.3 - fwd*0.2, -out
    if KIND == 'hammer':
        # elbow pinned at his side, forearm swings up, thumbs leading
        E = S + down*la*0.98 + fwd*0.03 + out*float(os.environ.get('OUTB', '0.08'))
        r = np.radians(135*s)
        fdir = down*np.cos(r) + fwd*np.sin(r)
        target = E + fdir*lb
        return target, -fwd + out*0.2, unit(fwd*np.cos(r) + up*np.sin(r))
    if KIND == 'arnold':
        bot = S + up*0.03 + fwd*float(os.environ.get('ARN_FWD', '0.29')) - out*0.02
        top = S + up*L*0.95 + out*0.10 + fwd*0.06
        target = bot*(1-s) + top*s + fwd*0.05*np.sin(np.pi*s)
        pole = (fwd*1.0 - up*0.8 + out*0.1)*(1-s) + (out*1.0 + fwd*0.2)*s
        thumb = unit(out*np.cos(np.pi*s) - fwd*np.sin(np.pi*s))      # palms toward him -> palms forward: thumbs sweep out, back, in
        return target, pole, thumb
    if KIND == 'upright':
        bot = S + down*L*0.93 + fwd*float(os.environ.get('UR_FWD', '0.23')) - out*0.09
        top = S + up*0.02 + fwd*float(os.environ.get('UR_TOP', '0.22')) - out*0.05
        target = bot*(1-s) + top*s + fwd*0.05*np.sin(np.pi*s)     # bowed out a little, clear of his belly
        return target, up*1.0 + out*0.9 - fwd*0.2, -out
    raise ValueError(KIND)

bells = []
if KIND == 'overhead':
    # one dumbbell, hanging by its top end in both palms; upper arms up by his head, elbows forward
    la, lb = lengths('Left')
    Mid = (S0['Left'] + S0['Right'])/2
    Emid = Mid + up*la*float(os.environ.get('EUP', '0.97')) + fwd*float(os.environ.get('EFWD', '-0.12'))
    DB_LEN = float(os.environ.get('DB_LEN', '0.20')); HEAD = 0.09*DB_LEN/0.30   # a smaller dumbbell: Chip's head is big and his arms short
    def wrist_mid(s):
        r = np.radians(float(os.environ.get('TOP', '45')) + (float(os.environ.get('BEND', '110')) - float(os.environ.get('TOP', '45')))*s)   # 0 = locked out overhead (tipped back a little so the dumbbell clears his head), 1 = lowered behind it
        return Emid + (up*np.cos(r) - fwd*np.sin(r))*lb*0.92
    def ohplan(side, sx, s):
        Wm = wrist_mid(s)
        return Wm + lat*sx*0.055 - fwd*0.01
    # Chip's arms are short, so the dumbbell can't hang straight down above his head: it hangs from the palms
    # angled back behind his head (more at the top), turning to nearly straight down as he lowers it
    def hang(s):
        b = np.radians(float(os.environ.get('TILT_TOP', '90'))*(1-s) + float(os.environ.get('TILT_BOT', '35'))*s)
        return unit(-up*np.cos(b) - fwd*np.sin(b))
    DBC = lambda s: wrist_mid(s) + hang(s)*(DB_LEN/2 - HEAD - 0.035)
SPREAD = {'Index': 4, 'Middle': 0, 'Ring': -4, 'Pinky': -8}
def cup_hand(Tf, Qf, side, sx, M, s=0.0):
    """Palm up under the dumbbell's top end, fingers pointing back and in around the handle, slightly curled."""
    from adjust import fromto
    h = I[side+'Hand']
    hv = hang(s); want = -fwd*0.75 - lat*sx*0.55
    long_t = M[:3,:3] @ unit(want - np.dot(want, hv)*hv)
    palm_t = M[:3,:3] @ (-hv)
    long_b = unit(world[I[side+'HandMiddle1']][:3,3] - world[h][:3,3])
    across_b = unit(world[I[side+'HandIndex1']][:3,3] - world[I[side+'HandPinky1']][:3,3])
    nrm_b = unit(np.cross(long_b, across_b))
    Wh = fk(Tf, Qf, par)
    # palm normal of the bind hand points to -nrm_b or +nrm_b depending on side; pick the one that is the palm
    palm_b = -nrm_b if side == 'Left' else nrm_b
    Rt = lift.frame(long_t, palm_t); Rb = lift.frame(long_b, palm_b)
    set_world_rot(Tf, Qf, par, h, Rt @ Rb.T @ world[h][:3,:3])
    Rh = fk(Tf, Qf, par)[h][:3,:3] @ world[h][:3,:3].T
    for fn, deg in SPREAD.items():
        for k in (1, 2, 3):
            n = side+'Hand%s%d' % (fn, k)
            if n in I: set_world_rot(Tf, Qf, par, I[n], rot(Rh @ across_b, 18 if k > 1 else 8) @ rot(Rh @ nrm_b, deg) @ Rh @ world[I[n]][:3,:3])
    for k in (1, 2, 3):
        n = side+'HandThumb%d' % k
        if n in I: set_world_rot(Tf, Qf, par, I[n], Rh @ world[I[n]][:3,:3])

# keep hanging dumbbells clear of his thighs: thighs as capsules (hip joint -> knee), radius measured off the mesh
from adjust import skin as _skin
_P0 = _skin(T[0], Q[0], par, world, d['V'], d['ji'], d['jw']); _W0 = fk(T[0], Q[0], par)
_dom = np.array([n.replace('mixamorig_','') for n in np.array(d['short'])[d['ji'][:,0]]])
def _seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab)/np.dot(ab, ab), 0, 1); return np.linalg.norm(P - (a + np.outer(t, ab)), axis=1)
THIGH_R = {sd: np.percentile(_seg_dist(_P0[_dom == sd+'UpLeg'], _W0[I[sd+'UpLeg']][:3,3], _W0[I[sd+'Leg']][:3,3]), 97) for sd in ('Left', 'Right')}
from glbmesh import load_glb as _lg
_DBV = _lg(lift.DBGLB)['V']; _DBV = (_DBV - _DBV.mean(0))*(0.30/np.ptp(_DBV[:,0]))
def clear_thighs(Tf, Qf, side, target, pole, thumb, margin=0.012):
    if KIND == 'overhead': return
    for _ in range(3):
        lift.reach(d, Tf, Qf, side, target, pole)
        lift.orient_hand(d, Tf, Qf, side, lift.forearm(d, Tf, Qf, side), thumb)
        W = fk(Tf, Qf, par); h = I[side+'Hand']
        _, a, cb = lift.grip_bind(d, side)
        tmp = np.array([0,0,1.0]) if abs(a[2]) < 0.9 else np.array([1.0,0,0]); u = unit(np.cross(a, tmp)); w = np.cross(a, u)
        Vb = _DBV[::3] @ np.c_[a, u, w].T + cb
        Mh = W[h] @ np.linalg.inv(world[h]); Vw = Vb @ Mh[:3,:3].T + Mh[:3,3]
        worst = 0; push = np.zeros(3)
        for sd in ('Left', 'Right'):
            A, B = W[I[sd+'UpLeg']][:3,3], W[I[sd+'Leg']][:3,3]
            dist = _seg_dist(Vw, A, B); deficit = THIGH_R[sd] + margin - dist.min()
            if deficit > worst:
                k = dist.argmin(); ab = B - A; tt = np.clip(np.dot(Vw[k]-A, ab)/np.dot(ab, ab), 0, 1)
                away = Vw[k] - (A + tt*ab); away[1] = 0; worst = deficit; push = unit(away)*deficit
        if worst <= 0: return
        target = target + push
for f in range(NF):
    M = fk(T[f], Q[f], par)[sp] @ np.linalg.inv(W0[sp])
    if KIND != 'overhead': lift.fist(d, T[f], Q[f])
    for side, sx in SIDES:
        if KIND == 'overhead':
            s = phase(f)
            target = (M @ np.r_[ohplan(side, sx, s), 1])[:3]
            lift.reach(d, T[f], Q[f], side, target, M[:3,:3] @ (fwd*1.0 + up*0.2 + lat*sx*0.3))
            cup_hand(T[f], Q[f], side, sx, M, s)
            continue
        s = phase(f, 0.5 if (KIND == 'hammer' and side == 'Right') else 0.0)
        tgt, pole, thumb = plan(side, sx, s)
        clear_thighs(T[f], Q[f], side, (M @ np.r_[tgt, 1])[:3], M[:3,:3] @ pole, M[:3,:3] @ thumb)
        if KIND == 'arnold':
            lift.roll_forearm(d, T[f], Q[f], side, M[:3,:3] @ thumb)
            lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), M[:3,:3] @ thumb)
if KIND == 'overhead':
    # pin the dumbbell to his right hand: its pose at frame 0 in that hand's bind space
    from glbmesh import load_glb
    G = load_glb(lift.DBGLB); a = np.array([1.0, 0, 0])           # the glb's long axis is x
    sc = DB_LEN/np.ptp(G['V'][:,0]); Vc = (G['V'] - G['V'].mean(0))*sc
    W = fk(T[0], Q[0], par); M0 = W[sp] @ np.linalg.inv(W0[sp])
    c = (M0 @ np.r_[DBC(phase(0)), 1])[:3]; ax = M0[:3,:3] @ (-hang(phase(0)))
    tmp = np.array([0, 0, 1.0]); u = unit(np.cross(ax, tmp)); w = np.cross(ax, u); Rr = np.c_[ax, u, w]
    Vw = Vc @ Rr.T + c; Nw = G['N'] @ Rr.T
    h = I['RightHand']; toBind = world[h] @ np.linalg.inv(W[h])
    Vb = (np.c_[Vw, np.ones(len(Vw))] @ toBind.T)[:,:3]; Nb = Nw @ toBind[:3,:3].T
    bells = [dict(name='Dumbbell', V=Vb, pvi=G['pvi'], N=Nb, UV=G['UV'], tex=G['tex'], texname='Dumbbell', joint=h)]
    # check how far the dumbbell's top end drifts from between his palms over the loop
    drift = 0
    for f in range(0, NF, 5):
        W = fk(T[f], Q[f], par); Mf = W[sp] @ np.linalg.inv(W0[sp])
        want = (Mf @ np.r_[DBC(phase(f)), 1])[:3]
        got = (W[h] @ np.linalg.inv(world[h]) @ np.r_[(toBind @ np.r_[c, 1])[:3], 1])[:3]
        drift = max(drift, np.linalg.norm(want - got))
    print('dumbbell drifts up to %.3f m from where the palms hold it' % drift)
else:
    bells = lift.dumbbells(d)
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'):
        fr = [0, int(REP*20/90), int(REP*34/90)] if KIND != 'hammer' else [0, int(REP*0.15), int(REP*0.4), int(REP*0.65)]
        lift.view(d, T, Q, bells, fr, ([[0.9,1.3,2.7],[0,1.1,0]], [[2.7,1.3,0.6],[0,1.1,0]]), KIND + '.png', W=220, H=300)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
