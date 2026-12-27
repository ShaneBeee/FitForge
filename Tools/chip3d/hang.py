"""Dead hang from Mixamo's Hanging Idle, with a doorway-style pull-up bar through his hands."""
import sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio, surface
from adjust import fk, skin
from glbmesh import load_glb
GLB = '/mnt/user-data/uploads/5d66d19f-Meshy_AI_Athletic_Man_30k_Triangles_20261219_texture_remesh_tri.glb'
d = surface.restore(rigio.load('/mnt/user-data/uploads/3716bc83-Hanging_Idle.fbx'), GLB)
par, names, world = d['par'], d['short'], d['world']
I = {n.replace('mixamorig_',''): i for i, n in enumerate(names)}
T, Q = d['T'].copy(), d['Q'].copy()
for f in range(1, len(Q)):
    fl = (Q[f]*Q[f-1]).sum(1) < 0; Q[f][fl] *= -1
LIFT = 0.08   # raise him (and the bar) so his feet are clearly off the floor
T[:,0,1] += LIFT
# where his fingers close: the middle of each hand's finger vertices, averaged over the loop
fing = [I['%sHand%s%d' % (s, n, k)] for s in ('Left','Right') for n in ('Index','Middle','Ring','Pinky') for k in (1,2,3)]
centres = []; drift = 0
for f in range(0, len(T), 10):
    P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
    for side in ('Left', 'Right'):
        js = [I['%sHand%s%d' % (side, n, k)] for n in ('Index','Middle','Ring','Pinky') for k in (1,2,3)]
        centres.append(P[np.isin(d['ji'][:,0], js)].mean(0))
centres = np.array(centres)
bar_y = centres[:,1].mean(); bar_z = centres[:,2].mean()
print('bar at y %.3f z %.3f; hands move up to %.3f m over the loop' % (bar_y, bar_z, np.ptp(centres[0::2],0).max()))
# feet must stay off the floor
low = min(skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])[:,1].min() for f in range(0, len(T), 10))
print('lowest point of his body %.3f m above the floor' % low)
def cyl(r, h, n, axis):
    a = np.linspace(0, 2*np.pi, n, endpoint=False); ring = np.c_[np.cos(a)*r, np.sin(a)*r]
    V = []; F = []
    for k in range(n):
        for s in (-h/2, h/2):
            p = np.zeros(3); p[axis] = s; o = [i for i in range(3) if i != axis]; p[o[0]], p[o[1]] = ring[k]; V.append(p)
    for k in range(n):
        k2 = (k+1) % n; F += [[2*k, 2*k2, 2*k+1], [2*k2, 2*k2+1, 2*k+1]]
    return np.array(V), np.array(F)
def mesh(parts):
    V = []; F = []; o = 0
    for v, f in parts: V.append(v); F.append(f+o); o += len(v)
    V = np.vstack(V); F = np.vstack(F); pvi = F.ravel(); N = np.zeros((len(pvi),3))
    for t, (a, b, c) in enumerate(F):
        n = np.cross(V[b]-V[a], V[c]-V[a]); N[3*t:3*t+3] = n/(np.linalg.norm(n)+1e-12)
    return V, pvi, N
bar = cyl(0.016, 1.0, 24, 0); bar = (bar[0] + [0, bar_y, bar_z], bar[1])
caps = []
for x in (-0.5, 0.5):
    v, f = cyl(0.035, 0.05, 24, 0); caps.append((v + [x, bar_y, bar_z], f))
steel = mesh([bar]); black = mesh(caps)
extras = [dict(name='Bar', V=steel[0], pvi=steel[1], N=steel[2], rgb=(0.62, 0.65, 0.68), rough=0.3, metal=1),
          dict(name='BarEnds', V=black[0], pvi=black[1], N=black[2], rgb=(0.1, 0.1, 0.11), rough=0.6)]
if __name__ == '__main__':
    rigio.write('/mnt/user-data/outputs/Chip3DDeadHang.usdz', d, T, Q, extras)
    print('written', len(T), 'frames')
