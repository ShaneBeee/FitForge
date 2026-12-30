"""Re-time an animation file: hold the frame where his hips are lowest for HOLD extra frames (a paused rep).
Usage: python3 retime.py src.usdz dst.usdz HOLD [EASE]"""
import sys, re, zipfile
src, dst, HOLD = sys.argv[1], sys.argv[2], int(sys.argv[3])
t = zipfile.ZipFile(src).read('Chip3D.usda').decode()
def samples(name):
    i = t.index(name + '.timeSamples = {\n'); j = t.index('            }\n', i)
    lines = t[i:j].split('\n')[1:]
    return i, j, [l for l in lines if l.strip()]
ti, tj, tl = samples('float3[] translations')
hips_y = [float(re.search(r'\[\(([^,]+), ([^,]+),', l).group(2)) for l in tl]
low = min(range(len(hips_y)), key=lambda k: hips_y[k]); nf = len(tl)
order = list(range(low + 1)) + [low]*HOLD + list(range(low + 1, nf))
def rebuild(lines):
    body = [re.sub(r'^(\s*)\d+:', lambda m: m.group(1) + '%d:', l) for l in lines]
    return '\n'.join(body[k] % n for n, k in enumerate(order)) + '\n'
out = t
for name in ('quatf[] rotations', 'float3[] translations'):
    i = out.index(name + '.timeSamples = {\n') + len(name + '.timeSamples = {\n'); j = out.index('            }\n', i)
    lines = [l for l in out[i:j].split('\n') if l.strip()]
    out = out[:i] + rebuild(lines) + out[j:]
out = re.sub(r'endTimeCode = \d+', 'endTimeCode = %d' % (len(order) - 1), out)
with zipfile.ZipFile(dst, 'w') as z:
    zi = zipfile.ZipInfo('Chip3D.usda', (2026,1,1,0,0,0)); zi.compress_type = zipfile.ZIP_STORED
    off = 30 + len('Chip3D.usda'); pad = (-(off + 4)) % 64                 # usdz wants its data 64-byte aligned
    zi.extra = b'\x34\x12' + pad.to_bytes(2, 'little') + b'\0'*pad
    z.writestr(zi, out.encode())
print('lowest at frame %d of %d; now %d frames' % (low, nf, len(order)))
