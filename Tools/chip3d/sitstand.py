"""Chair sit-to-stand from Mixamo's Air Squat: the chair behind him, he sits down slowly (about 3 s), his
backside just touching the seat, then stands. Frames that would take him below the seat are held at the
first touch, and the lowering half is slowed down."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface, lift
from adjust import fk, skin
GLB = '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'
d = surface.restore(rigio.load('/mnt/user-data/uploads/6ea47b1d-Air_Squat.fbx'), GLB)
par, names, world = d['par'], d['short'], d['world']
I = {n.replace('mixamorig_',''): i for i, n in enumerate(names)}; d['I'] = I
T, Q = d['T'].copy(), d['Q'].copy()
for f in range(1, len(Q)):
    fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
NF0 = len(T)
dom = np.array([n.replace('mixamorig_','') for n in np.array(names)[d['ji'][:,0]]])
seatv = np.isin(dom, ['Hips', 'LeftUpLeg', 'RightUpLeg'])
SEAT = lift.CHAIR_SEAT
# the chair stands just behind his calves and heels (he faces +z): its front at least 2 cm behind them all the way down
legv = np.array([n.startswith(('LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot', 'LeftToe', 'RightToe')) for n in dom])
legback = min(skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[legv & True][:,2].min() for f in range(0, NF0, 2))
EDGE = legback - float(os.environ.get('GAP', '0.02'))
def low(f):
    P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[seatv]
    # his backside over the seat: the lowest point of the hips and upper thighs behind the seat's front edge
    b = P[P[:,2] < EDGE - 0.03]
    if not len(b): return 9.0, None
    return b[:,1].min(), b[np.argmin(b[:,1])]
lows = [low(f) for f in range(NF0)]
ys = np.array([l[0] for l in lows]); bot = int(np.argmin(ys))
touch = next(f for f in range(bot + 1) if ys[f] <= SEAT + 0.003) if ys.min() < SEAT + 0.003 else bot
rise = next((f for f in range(bot, NF0) if ys[f] > SEAT + 0.003), NF0 - 1)
print('lowest %.3f at frame %d; touches the seat at %d, leaves it at %d' % (ys.min(), bot, touch, rise))
# timeline: lower slowly to the touch (about 3 s at 30 fps), a short touch, then stand at the recorded speed
SLOW = float(os.environ.get('SLOW', '2.5'))
order = []
n_down = int(round(touch*SLOW))
for k in range(n_down): order.append(k/SLOW)
order += [touch]*8
order += list(range(rise, NF0))
def interp(t):
    a = int(np.floor(t)); b = min(a + 1, NF0 - 1); w = t - a
    q = Q[a]*(1 - w) + Q[b]*w*np.sign((Q[a]*Q[b]).sum(1, keepdims=True))
    return T[a]*(1 - w) + T[b]*w, q/np.linalg.norm(q, axis=1, keepdims=True)
TT, QQ = zip(*[interp(t) for t in order]); T, Q = np.array(TT), np.array(QQ); NF = len(T)
contact = lows[touch][1]
props = [lift.chair(z=EDGE, yaw=0)]; bells = []
if __name__ == '__main__':
    from scipy.spatial import cKDTree
    tr = cKDTree(props[0]['V']); near = {}
    for f in range(0, NF, 3):
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw']); dd, _ = tr.query(P); m = dd < 0.01
        for n_, x in zip(dom[m], dd[m]): near[str(n_)] = min(near.get(str(n_), 9), round(float(x), 3))
    print('frames', NF, 'near chair', near)
    if os.environ.get('VIEW'):
        k = n_down + 4
        lift.view(d, T, Q, props, (0, n_down//2, k), ([[2.6,1.1,0.4],[0,0.7,0]], [[1.4,1.2,2.4],[0,0.7,0]]), 'sit.png', W=220, H=280)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, props); print('written', NF, 'frames')
