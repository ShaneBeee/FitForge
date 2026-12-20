"""Swap Meshy's own surface back onto a Mixamo-rigged Chip: smooth normals, full colour texture, normal map."""
import numpy as np
from scipy.spatial import cKDTree
from glbmesh import load_glb
def restore(d, glb_path, height_m=1.78, tex_size=2048):
    m = load_glb(glb_path, tex_size)
    V = m['V'].copy(); V[:,1] -= V[:,1].min(); V *= height_m / V[:,1].max()
    # per-vertex normals of the Meshy mesh (corner normals averaged by vertex index)
    nv = np.zeros((len(V),3)); np.add.at(nv, m['pvi'], m['N']); nv /= np.linalg.norm(nv, axis=1, keepdims=True) + 1e-12
    dist, idx = cKDTree(V).query(d['V'])
    d = dict(d)
    d['N'] = nv[idx][d['pvi']]
    d['body_tex'] = {k: m['tex'][k] for k in ('color', 'normal') if k in m['tex']}
    print('surface match: %d of %d vertices within 1 mm (worst %.4f m)' % ((dist < 0.001).sum(), len(dist), dist.max()))
    return d
