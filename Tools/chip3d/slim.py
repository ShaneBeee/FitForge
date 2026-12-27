"""Turns a full demo file (Chip3D<Name>.usdz) into a small animation file (Chip3D<Name>Anim.usdz) for the shared Chip:
the animation, skeleton and prop shapes are kept exactly; Chip's body becomes a single tiny triangle, and every
textured material becomes plain grey with its texture files dropped. The app swaps in the real body from
Chip3DBody.usdz and paints the props from Chip3DProps.usdz."""
import sys, re, zipfile, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import rigio

def block(t, start):
    i = t.index(start); j = t.index('\n    }\n', i); return i, j + 7

def slim(src, dst):
    t = zipfile.ZipFile(src).read('Chip3D.usda').decode()
    i, j = block(t, '    def Mesh "Body"')
    body = t[i:j]
    m = re.search(r'matrix4d\[\] bindTransforms = \[\( \(([^)]*)\)', t)
    stub = rigio._mesh('Body', np.array([[0, 1.0, 0], [0.001, 1.0, 0], [0, 1.001, 0]]), np.arange(3), np.tile([0, 0, 1.0], (3, 1)),
                       np.zeros((3, 2)), 'Skin', (np.zeros((3, 1), int), np.ones((3, 1))), np.eye(4))
    t = t[:i] + stub + t[j:]
    for name in re.findall(r'def Material "([^"]+)"', t):
        i, j = block(t, '    def Material "%s"' % name)
        if 'UsdUVTexture' in t[i:j]:
            t = t[:i] + rigio._plain(name, (0.5, 0.5, 0.5), 0.6, 0) + t[j:]
    assert 'UsdUVTexture' not in t and 'textures/' not in t
    usda = t.encode()
    with zipfile.ZipFile(dst, 'w') as z:
        zi = zipfile.ZipInfo('Chip3D.usda', (2026,1,1,0,0,0)); zi.compress_type = zipfile.ZIP_STORED
        off = 30 + len('Chip3D.usda'); pad = (-(off + 4)) % 64
        zi.extra = b'\x34\x12' + pad.to_bytes(2, 'little') + b'\0'*pad
        z.writestr(zi, usda)
    return len(usda)

if __name__ == '__main__':
    import glob, os
    src_dir, out_dir = sys.argv[1], sys.argv[2]
    for f in sorted(glob.glob(src_dir + '/Chip3D*.usdz')):
        n = os.path.basename(f)[:-5]
        if n in ('Chip3DBody', 'Chip3DProps') or n.endswith('Anim'): continue
        sz = slim(f, '%s/%sAnim.usdz' % (out_dir, n)); print(n, '%.2f MB' % (sz/1e6))
