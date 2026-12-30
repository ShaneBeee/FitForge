"""A Mixamo animation used as recorded, on the athletic Chip: RAW=<uploads fbx> WRITE=<out>."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from adjust import skin
d, T, Q = lift.load(os.environ['RAW'])
T[:, 0, 1] += float(os.environ.get('LIFT', '0'))
lows = [skin(T[f], Q[f], d['par'], d['world'], d['V'], d['ji'], d['jw'])[:,1].min() for f in range(0, len(T), 3)]
print('lowest body point over the loop: %.3f .. %.3f' % (min(lows), max(lows)))
bells = []; props = []
if __name__ == '__main__' and os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q); print('written', len(T), 'frames')
