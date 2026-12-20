import json, struct, sys, os, numpy as np, zipfile, io
from PIL import Image
src, outdir = sys.argv[1], sys.argv[2]
data = open(src,'rb').read()
jl = struct.unpack_from('<I', data, 12)[0]
gj = json.loads(data[20:20+jl])
bin_off = 20+jl+8
binb = data[bin_off:]
def acc(i):
    a = gj['accessors'][i]; bv = gj['bufferViews'][a['bufferView']]
    n = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    dt = {5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']]
    off = bv.get('byteOffset',0)+a.get('byteOffset',0)
    stride = bv.get('byteStride')
    item = np.dtype(dt).itemsize*n
    if stride and stride != item:
        raw = np.frombuffer(binb, np.uint8, count=stride*a['count'], offset=off).reshape(-1,stride)[:,:item]
        return np.frombuffer(raw.tobytes(), dt).reshape(-1,n)
    return np.frombuffer(binb, dt, count=a['count']*n, offset=off).reshape(-1,n)
print('meshes', len(gj['meshes']), [len(m['primitives']) for m in gj['meshes']])
os.makedirs(outdir, exist_ok=True)
lines=['mtllib chip.mtl']; base=1; mats=set()
for m in gj['meshes']:
    for p in m['primitives']:
        P = acc(p['attributes']['POSITION']); UV = acc(p['attributes']['TEXCOORD_0']); N = acc(p['attributes']['NORMAL'])
        I = acc(p['indices']).reshape(-1,3)
        print('verts', len(P), 'tris', len(I), 'min', P.min(0), 'max', P.max(0))
        # stand him on the floor, 170 cm tall, in centimetres (Mixamo's unit)
        P=P.astype(float); P[:,1]-=P[:,1].min(); P*=float(__import__("os").environ.get("HEIGHT_CM","170"))/P[:,1].max()
        print('scaled to', P.min(0).round(2), P.max(0).round(2))
        lines += ['v %.6f %.6f %.6f'%tuple(v) for v in P]
        lines += ['vt %.6f %.6f'%(u,1-v) for u,v in UV]
        lines += ['vn %.6f %.6f %.6f'%tuple(v) for v in N]
        mi = p.get('material',0); mats.add(mi)
        lines.append(f'usemtl m{mi}')
        lines += ['f '+' '.join(f'{k+base}/{k+base}/{k+base}' for k in t) for t in I]
        base += len(P)
open(f'{outdir}/chip.obj','w').write('\n'.join(lines)+'\n')
mtl=[]
for mi in sorted(mats):
    mat = gj['materials'][mi]; tex = mat.get('pbrMetallicRoughness',{}).get('baseColorTexture')
    mtl += [f'newmtl m{mi}','Kd 1 1 1']
    if tex is not None:
        img = gj['images'][gj['textures'][tex['index']]['source']]
        bv = gj['bufferViews'][img['bufferView']]
        im = Image.open(io.BytesIO(binb[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB')
        print('texture', im.size)
        im.resize((2048,2048)).save(f'{outdir}/chip_color.png')
        mtl.append('map_Kd chip_color.png')
open(f'{outdir}/chip.mtl','w').write('\n'.join(mtl)+'\n')
