"""Load a Mixamo FBX (skeleton, skinned mesh, texture, animation) and write a RealityKit-ready USDZ."""
import sys, os, zipfile, io, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fbxparse import parse
KT = 46186158000
def euler(e):
    x, y, z = np.radians(e)
    Rx = np.array([[1,0,0],[0,np.cos(x),-np.sin(x)],[0,np.sin(x),np.cos(x)]])
    Ry = np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    Rz = np.array([[np.cos(z),-np.sin(z),0],[np.sin(z),np.cos(z),0],[0,0,1]])
    return Rz @ Ry @ Rx
from adjust import mq
def load(src, fps=30):
    r = parse(src); objs = r.get('Objects'); byid = {c.props[0]: c for c in objs.children}
    cons = r.get('Connections').children
    def isa(i, n): return i in byid and byid[i].name == n
    def p70(c, key, default):
        p = c.get('Properties70')
        for q in (p.children if p else []):
            if q.props[0] == key: return np.array(q.props[4:7], float)
        return np.array(default, float)
    parent_of = {c.props[1]: c.props[2] for c in cons if c.props[0]=='OO' and isa(c.props[1],'Model') and isa(c.props[2],'Model')}
    bones = [c for c in objs.children if c.name=='Model' and c.props[2]=='LimbNode']
    ids = [b.props[0] for b in bones]; order = []
    def visit(i):
        order.append(i)
        for j in ids:
            if parent_of.get(j) == i: visit(j)
    for i in ids:
        if parent_of.get(i) not in ids: visit(i)
    bid = {b: k for k, b in enumerate(order)}; bones = [byid[i] for i in order]
    par = [bid.get(parent_of.get(i), -1) for i in order]
    short = [b.props[1].split('\x00')[0].replace('mixamorig:', 'mixamorig_') for b in bones]
    paths = []
    for i in range(len(bones)): paths.append(short[i] if par[i] < 0 else paths[par[i]] + '/' + short[i])
    # animation
    cn = {}
    for c in cons:
        if c.props[0]=='OP' and isa(c.props[2],'AnimationCurveNode'):
            cv = byid[c.props[1]]; cn.setdefault(c.props[2], {})[c.props[3][-1]] = (cv.get('KeyTime').props[0]/KT, cv.get('KeyValueFloat').props[0].astype(float))
    curves = {}
    for c in cons:
        if c.props[0]=='OP' and c.props[2] in bid and isa(c.props[1],'AnimationCurveNode'):
            curves[(bid[c.props[2]], c.props[3])] = cn.get(c.props[1], {})
    stack = next((c for c in objs.children if c.name=='AnimationStack'), None)
    stop = p70(stack, 'LocalStop', [0])[0]/KT if stack else 0
    nf = int(round(stop*fps)) + 1; times = np.arange(nf)/fps
    def track(i, prop, default):
        out = np.tile(default, (nf,1))
        for k, ax in enumerate('XYZ'):
            c = curves.get((i, prop), {}).get(ax)
            if c: out[:,k] = np.interp(times, c[0], c[1])
        return out
    T = []; Q = []
    for i, b in enumerate(bones):
        pre = euler(p70(b, 'PreRotation', [0,0,0]))
        T.append(track(i, 'Lcl Translation', p70(b, 'Lcl Translation', [0,0,0])))
        Q.append(np.array([mq(pre @ euler(e)) for e in track(i, 'Lcl Rotation', p70(b, 'Lcl Rotation', [0,0,0]))]))
    T = np.stack(T, 1); Q = np.stack(Q, 1)
    # bind
    clusters = [c for c in objs.children if c.name=='Deformer' and c.props[2]=='Cluster']
    cl_bone = {c.props[2]: bid[c.props[1]] for c in cons if c.props[0]=='OO' and c.props[1] in bid and isa(c.props[2],'Deformer')}
    world = [None]*len(bones)
    for c in clusters: world[cl_bone[c.props[0]]] = c.get('TransformLink').props[0].reshape(4,4).T
    for i, b in enumerate(bones):
        if world[i] is None:
            L = np.eye(4); L[:3,:3] = euler(p70(b,'PreRotation',[0,0,0])); L[:3,3] = p70(b,'Lcl Translation',[0,0,0])
            world[i] = (world[par[i]] if par[i] >= 0 else np.eye(4)) @ L
    world = np.array(world)
    rest = np.array([world[i] if par[i] < 0 else np.linalg.inv(world[par[i]]) @ world[i] for i in range(len(bones))])
    meshT = world[cl_bone[clusters[0].props[0]]] @ clusters[0].get('Transform').props[0].reshape(4,4).T
    g = next(c for c in objs.children if c.name=='Geometry')
    V = g.get('Vertices').props[0].reshape(-1,3).copy()
    pvi = g.get('PolygonVertexIndex').props[0].copy(); e = pvi < 0; pvi[e] = ~pvi[e]
    ne = g.get('LayerElementNormal'); N = ne.get('Normals').props[0].reshape(-1,3)[ne.get('NormalsIndex').props[0]]
    ue = g.get('LayerElementUV'); UV = ue.get('UV').props[0].reshape(-1,2)[ue.get('UVIndex').props[0]]
    Wt = np.zeros((len(V), len(bones)))
    for c in clusters:
        ix = c.get('Indexes')
        if ix is not None: Wt[ix.props[0], cl_bone[c.props[0]]] += c.get('Weights').props[0]
    ji = np.argsort(-Wt, 1)[:, :4]; jw = np.take_along_axis(Wt, ji, 1); jw /= np.maximum(jw.sum(1, keepdims=True), 1e-9)
    tex = bytes(next(c for c in objs.children if c.name=='Video').get('Content').props[0])
    # Mixamo files in centimetres (a 170-unit-tall character): convert everything to metres
    if V[:,1].max() > 10:
        k = 0.01
        V = V*k; T = T*k
        world = world.copy(); world[:,:3,3] *= k
        rest = rest.copy(); rest[:,:3,3] *= k
        meshT = meshT.copy(); meshT[:3,3] *= k
    return dict(par=par, short=short, paths=paths, T=T, Q=Q, world=world, rest=rest, meshT=meshT, V=V, pvi=pvi, N=N, UV=UV, ji=ji, jw=jw, tex=tex, fps=fps)

def _m4(M): return '( ' + ', '.join('(' + ', '.join('%.9g'%v for v in M.T[r]) + ')' for r in range(4)) + ' )'
def _arr(a, fmt): return '[' + ', '.join(fmt % tuple(x) for x in a) + ']'
PAD_K = 1
def _mesh(name, V, pvi, N, UV, mat, skin=None, meshT=None):
    s = '    def Mesh "%s" (\n        prepend apiSchemas = [%s"MaterialBindingAPI"]\n    )\n    {\n' % (name, '"SkelBindingAPI", ' if skin else '')
    s += '        uniform bool doubleSided = 0\n        uniform token subdivisionScheme = "none"\n'
    s += '        int[] faceVertexCounts = [%s]\n' % ', '.join(['3']*(len(pvi)//3))
    s += '        int[] faceVertexIndices = [%s]\n' % ', '.join(map(str, pvi))
    s += '        point3f[] points = %s\n' % _arr(V, '(%.6g, %.6g, %.6g)')
    s += '        normal3f[] normals = %s (\n            interpolation = "faceVarying"\n        )\n' % _arr(N, '(%.5g, %.5g, %.5g)')
    if UV is not None:
        s += '        texCoord2f[] primvars:st = %s (\n            interpolation = "faceVarying"\n        )\n' % _arr(UV, '(%.6g, %.6g)')
    if skin:
        ji, jw = skin
        if ji.shape[1] < PAD_K:                     # every skinned mesh in a file gets the same number of bones per vertex
            ji = np.c_[ji, np.zeros((len(ji), PAD_K - ji.shape[1]), int)]; jw = np.c_[jw, np.zeros((len(jw), PAD_K - jw.shape[1]))]
        K = ji.shape[1]
        s += '        int[] primvars:skel:jointIndices = [%s] (\n            elementSize = %d\n            interpolation = "vertex"\n        )\n' % (', '.join(map(str, ji.ravel())), K)
        s += '        float[] primvars:skel:jointWeights = [%s] (\n            elementSize = %d\n            interpolation = "vertex"\n        )\n' % (', '.join('%.5g'%w for w in jw.ravel()), K)
        s += '        matrix4d primvars:skel:geomBindTransform = %s\n' % _m4(meshT)
        s += '        rel skel:skeleton = </Chip3D/Skel>\n'
    s += '        rel material:binding = </Chip3D/%s>\n    }\n' % mat
    return s
def _plain(name, rgb, rough=0.6, metal=0.0):
    return '''    def Material "%s"
    {
        token outputs:surface.connect = </Chip3D/%s/Surface.outputs:surface>
        def Shader "Surface"
        {
            uniform token info:id = "UsdPreviewSurface"
            color3f inputs:diffuseColor = (%g, %g, %g)
            float inputs:roughness = %g
            float inputs:metallic = %g
            token outputs:surface
        }
    }
''' % (name, name, rgb[0], rgb[1], rgb[2], rough, metal)
def _textured(name, prefix, tex):
    m = '    def Material "%s"\n    {\n        token outputs:surface.connect = </Chip3D/%s/Surface.outputs:surface>\n' % (name, name)
    m += '        def Shader "Surface"\n        {\n            uniform token info:id = "UsdPreviewSurface"\n'
    m += '            color3f inputs:diffuseColor.connect = </Chip3D/%s/Color.outputs:rgb>\n' % name
    if 'normal' in tex: m += '            normal3f inputs:normal.connect = </Chip3D/%s/Normal.outputs:rgb>\n' % name
    if 'mr' in tex:
        m += '            float inputs:roughness.connect = </Chip3D/%s/MR.outputs:g>\n            float inputs:metallic.connect = </Chip3D/%s/MR.outputs:b>\n' % (name, name)
    m += '            token outputs:surface\n        }\n'
    def sh(node, key, space, outs, extra=''):
        return ('        def Shader "%s"\n        {\n            uniform token info:id = "UsdUVTexture"\n            asset inputs:file = @textures/%s_%s.png@\n'
                '            float2 inputs:st.connect = </Chip3D/%s/UV.outputs:result>\n            token inputs:sourceColorSpace = "%s"\n%s%s        }\n') % (node, prefix, key, name, space, extra, outs)
    m += sh('Color', 'color', 'sRGB', '            float3 outputs:rgb\n')
    if 'normal' in tex: m += sh('Normal', 'normal', 'raw', '            float3 outputs:rgb\n', '            float4 inputs:scale = (2, 2, 2, 1)\n            float4 inputs:bias = (-1, -1, -1, 0)\n')
    if 'mr' in tex: m += sh('MR', 'mr', 'raw', '            float outputs:g\n            float outputs:b\n')
    m += '        def Shader "UV"\n        {\n            uniform token info:id = "UsdPrimvarReader_float2"\n            string inputs:varname = "st"\n            float2 outputs:result\n        }\n    }\n'
    return m
def write(dst, d, T, Q, extras=(), stub=False, prop_tex=None):
    """extras: list of dicts(name, V, pvi, N, rgb, rough, metal, joint=None) - joint pins the mesh rigidly to that bone.
    stub=True writes an animation file for the shared Chip: same skeleton, animation and props, but the Body mesh is a
    single tiny triangle with a plain material (the app swaps in the real body from Chip3DBody.usdz)."""
    nf = len(T); fps = d['fps']; nb = len(d['par']); files = {}
    J = '[' + ', '.join('"%s"' % p for p in d['paths']) + ']'
    L = ['#usda 1.0\n(\n    defaultPrim = "Chip3D"\n    metersPerUnit = 1\n    upAxis = "Y"\n    startTimeCode = 0\n    endTimeCode = %d\n    timeCodesPerSecond = %d\n)\n' % (nf-1, fps)]
    L.append('def SkelRoot "Chip3D" (\n    prepend apiSchemas = ["SkelBindingAPI"]\n)\n{\n    rel skel:skeleton = </Chip3D/Skel>\n    rel skel:animationSource = </Chip3D/Skel/Anim>\n')
    L.append('    def Skeleton "Skel" (\n        prepend apiSchemas = ["SkelBindingAPI"]\n    )\n    {\n        uniform token[] joints = %s\n        uniform matrix4d[] bindTransforms = [%s]\n        uniform matrix4d[] restTransforms = [%s]\n        rel skel:animationSource = </Chip3D/Skel/Anim>\n' % (J, ', '.join(_m4(w) for w in d['world']), ', '.join(_m4(w) for w in d['rest'])))
    L.append('        def SkelAnimation "Anim"\n        {\n            uniform token[] joints = %s\n' % J)
    L.append('            float3[] translations.timeSamples = {\n' + ''.join('                %d: %s,\n' % (f, _arr(T[f], '(%.6g, %.6g, %.6g)')) for f in range(nf)) + '            }\n')
    L.append('            quatf[] rotations.timeSamples = {\n' + ''.join('                %d: %s,\n' % (f, _arr(Q[f], '(%.7g, %.7g, %.7g, %.7g)')) for f in range(nf)) + '            }\n')
    L.append('            half3[] scales = %s\n        }\n    }\n' % _arr(np.ones((nb,3)), '(%g, %g, %g)'))
    if stub:
        h = d['world'][0][:3,3]; Vs = np.array([h, h + [0.001, 0, 0], h + [0, 0.001, 0]])
        L.append(_mesh('Body', Vs, np.arange(3), np.tile([0, 0, 1.0], (3, 1)), np.zeros((3, 2)), 'Skin', (np.zeros((3, 1), int), np.ones((3, 1))), np.eye(4)))
    else:
        L.append(_mesh('Body', d['V'], d['pvi'], d['N'], d['UV'], 'Skin', (d['ji'], d['jw']), d['meshT']))
    for e in extras:
        skin = None
        if e.get('ji') is not None:                       # a prop that stretches between bones (a band)
            skin = (np.asarray(e['ji']), np.asarray(e['jw']))
        elif e.get('joint') is not None:
            n = len(e['V']); skin = (np.full((n,1), e['joint']), np.ones((n,1)))
        L.append(_mesh(e['name'], e['V'], e['pvi'], e['N'], e.get('UV'), e['name']+'Mat', skin, np.eye(4)))
        if e.get('tex') and not (prop_tex if prop_tex is not None else not stub):
            L.append(_plain(e['name']+'Mat', (0.5, 0.5, 0.5), 0.5, 0))   # the app paints it from Chip3DProps.usdz
        elif e.get('tex'):
            tn = e.get('texname', e['name'])   # props of the same kind share one set of texture files
            L.append(_textured(e['name']+'Mat', tn, e['tex'])); files.update({'textures/%s_%s.png'%(tn,k): v for k, v in e['tex'].items()})
        else:
            L.append(_plain(e['name']+'Mat', e['rgb'], e.get('rough',0.6), e.get('metal',0)))
    if stub:
        L.append(_plain('Skin', (0.8, 0.6, 0.5)))
        L.append('}\n')
    elif d.get('body_tex'):
        L.append(_textured('Skin', 'chip', d['body_tex']))
        files.update({'textures/chip_%s.png' % k: v for k, v in d['body_tex'].items()})
        L.append('}\n')
    else:
      L.append('''    def Material "Skin"
    {
        token outputs:surface.connect = </Chip3D/Skin/Surface.outputs:surface>
        def Shader "Surface"
        {
            uniform token info:id = "UsdPreviewSurface"
            color3f inputs:diffuseColor.connect = </Chip3D/Skin/Color.outputs:rgb>
            float inputs:roughness = 0.8
            float inputs:metallic = 0
            token outputs:surface
        }
        def Shader "Color"
        {
            uniform token info:id = "UsdUVTexture"
            asset inputs:file = @textures/chip_color.png@
            float2 inputs:st.connect = </Chip3D/Skin/UV.outputs:result>
            token inputs:sourceColorSpace = "sRGB"
            float3 outputs:rgb
        }
        def Shader "UV"
        {
            uniform token info:id = "UsdPrimvarReader_float2"
            string inputs:varname = "st"
            float2 outputs:result
        }
    }
}
''')
    usda = ''.join(L).encode()
    def add(z, name, data):
        zi = zipfile.ZipInfo(name, (2026,1,1,0,0,0)); zi.compress_type = zipfile.ZIP_STORED
        off = z.fp.tell() + 30 + len(name); pad = (-(off + 4)) % 64
        zi.extra = b'\x34\x12' + pad.to_bytes(2,'little') + b'\0'*pad
        z.writestr(zi, data)
    with zipfile.ZipFile(dst, 'w') as z:
        add(z, 'Chip3D.usda', usda)
        if not stub and not d.get('body_tex'): add(z, 'textures/chip_color.png', d['tex'])
        for name, data in files.items(): add(z, name, data)
    return len(usda)
