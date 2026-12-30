"""Kettlebell swing from Mixamo, with a kettlebell built here (round cast-iron bell, flat base, arched handle):
both hands re-reached onto the handle side by side, fists gripping, thumbs toward each other; the bell hangs
along the line of his arms and is pinned to his right hand. Also writes nothing else; see lift.kettlebell()."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
import lift, rigio
from lift import unit
from adjust import fk
d, T, Q = lift.load('/mnt/user-data/uploads/48985830-Kettlebell_Swing.fbx')
I, par, world = d['I'], d['par'], d['world']
NF = len(T); T = T.copy(); Q = Q.copy()
GRIP_HALF = float(os.environ.get('GRIP_HALF', '0.045'))

kettlebell = lift.kettlebell


# the recording swings the bell overhead; the exercise floats it to chest height, so the arms' swing is
# eased down above 55 degrees from hanging, topping out at CAP degrees (90 = arms level)
CAP = float(os.environ.get('CAP', '88'))
def elev(f):
    W = fk(T[f], Q[f], par); G = (W[I['LeftHand']][:3,3] + W[I['RightHand']][:3,3])/2
    Sm = (W[I['LeftArm']][:3,3] + W[I['RightArm']][:3,3])/2; v = G - Sm
    return np.degrees(np.arccos(np.clip(np.dot(unit(v), [0, -1.0, 0]), -1, 1)))
EMAX = max(elev(f) for f in range(NF))
def capped(e, knee=55.0):
    return e if e <= knee else knee + (CAP - knee)*(e - knee)/(EMAX - knee)
for f in range(NF):
    lift.fist(d, T[f], Q[f])
    W = fk(T[f], Q[f], par)
    L, R = W[I['LeftHand']][:3,3], W[I['RightHand']][:3,3]; G = (L + R)/2
    Sm = (W[I['LeftArm']][:3,3] + W[I['RightArm']][:3,3])/2
    lat = unit(W[I['LeftArm']][:3,3] - W[I['RightArm']][:3,3])
    v = G - Sm; e = np.degrees(np.arccos(np.clip(np.dot(unit(v), [0, -1.0, 0]), -1, 1)))
    if e > 55:
        ax = unit(np.cross(v, [0, -1.0, 0]))                  # turning about this lowers the arms
        a = np.radians(e - capped(e)); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
        G = Sm + (np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K) @ v
    arm = unit(G - Sm)
    for side, sx in (('Left', 1), ('Right', -1)):
        pole = W[I[side+'ForeArm']][:3,3] - (W[I[side+'Arm']][:3,3] + W[I[side+'Hand']][:3,3])/2
        lift.reach(d, T[f], Q[f], side, G + lat*sx*GRIP_HALF, pole)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), -lat*sx)

# pin the bell to the right fist, hanging along the arms, at frame 0
KV, KF, KN, top = kettlebell()
W = fk(T[0], Q[0], par); h = I['RightHand']
_, a, cb = lift.grip_bind(d, 'Right')
grip_w = (W[h] @ np.linalg.inv(world[h]) @ np.r_[cb, 1])[:3]                 # right fist's grip point, world
Lg = (fk(T[0], Q[0], par)[I['LeftHand']] @ np.linalg.inv(world[I['LeftHand']]) @ np.r_[lift.grip_bind(d, 'Left')[2], 1])[:3]
mid = (grip_w + Lg)/2
Sm = (W[I['LeftArm']][:3,3] + W[I['RightArm']][:3,3])/2
hang = unit(mid - Sm); lat = unit(W[I['LeftArm']][:3,3] - W[I['RightArm']][:3,3]); lat = unit(lat - np.dot(lat, hang)*hang)
Rk = np.c_[lat, -hang, np.cross(lat, -hang)]                                # bell x = across, y = up toward the hands
Vw = (KV - top) @ Rk.T + mid - hang*0.008; Nw = KN @ Rk.T
toBind = world[h] @ np.linalg.inv(W[h])
Vb = (np.c_[Vw, np.ones(len(Vw))] @ toBind.T)[:,:3]; Nb = Nw @ toBind[:3,:3].T
pvi = KF.reshape(-1)
bells = [dict(name='Kettlebell', V=Vb[pvi], pvi=np.arange(len(pvi)), N=Nb[pvi], rgb=(0.13, 0.13, 0.14), rough=0.45, metal=0.7, joint=h)]
props = []
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'): lift.view(d, T, Q, bells, (0, 15, 30, 45), ([[2.6,1.0,0.8],[0,0.8,0.2]], [[0.8,1.0,2.8],[0,0.8,0.2]]), 'kb.png', W=220, H=280)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells); print('written', NF, 'frames')
