import json, struct, io, numpy as np
from PIL import Image
def load_glb(path, tex_size=1024):
    d=open(path,'rb').read(); jl=struct.unpack_from('<I',d,12)[0]; g=json.loads(d[20:20+jl]); b=d[20+jl+8:]
    def acc(i):
        a=g['accessors'][i]; bv=g['bufferViews'][a['bufferView']]
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dt={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']]
        off=bv.get('byteOffset',0)+a.get('byteOffset',0); st=bv.get('byteStride'); item=np.dtype(dt).itemsize*n
        if st and st!=item:
            raw=np.frombuffer(b,np.uint8,count=st*a['count'],offset=off).reshape(-1,st)[:,:item]
            return np.frombuffer(raw.tobytes(),dt).reshape(-1,n).astype(float)
        return np.frombuffer(b,dt,count=a['count']*n,offset=off).reshape(-1,n).astype(float)
    p=g['meshes'][0]['primitives'][0]
    V=acc(p['attributes']['POSITION']); N=acc(p['attributes']['NORMAL']); UV=acc(p['attributes']['TEXCOORD_0'])
    idx=acc(p['indices']).astype(int).ravel()
    mat=g['materials'][p.get('material',0)]; pbr=mat.get('pbrMetallicRoughness',{})
    def img(ti):
        im=g['images'][g['textures'][ti]['source']]; bv=g['bufferViews'][im['bufferView']]
        pil=Image.open(io.BytesIO(b[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB').resize((tex_size,tex_size), Image.LANCZOS)
        out=io.BytesIO(); pil.save(out,'PNG'); return out.getvalue()
    tex={}
    if 'baseColorTexture' in pbr: tex['color']=img(pbr['baseColorTexture']['index'])
    if 'normalTexture' in mat: tex['normal']=img(mat['normalTexture']['index'])
    if 'metallicRoughnessTexture' in pbr: tex['mr']=img(pbr['metallicRoughnessTexture']['index'])
    return dict(V=V, pvi=idx, N=N[idx], UV=np.c_[UV[idx,0], 1-UV[idx,1]], tex=tex)
