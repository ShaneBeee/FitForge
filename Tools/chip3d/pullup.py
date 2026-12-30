"""Pull-up bar demos built from the dead hang (hang.py: Mixamo's Hanging Idle under the bar, held at its first frame).
His hands stay fixed on the bar; the body is moved and the arms (or legs) re-reached each frame.
KIND = pullup | chinup (palms facing him, hands a little narrower) | negative (slow 3-second lowering from the
top, quick hop back up) | scapular (straight arms, shoulders pulled down so the body rises a few cm)
| kneeraise (knees curled up to hip height) | legraise (straight legs lifted to hip height)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
exec(open('/home/claude/fbx/hang.py').read().replace("if __name__ == '__main__':", "if False:"))
import lift
from lift import unit, smooth
from adjust import fk, skin, set_world_rot, mq, qm, fromto
KIND = os.environ.get('KIND', 'pullup')
d['I'] = I
def mix_rot(Ra, Rb, t):
    qa, qb = mq(Ra), mq(Rb)
    if np.dot(qa, qb) < 0: qb = -qb
    q = qa*(1-t) + qb*t; return qm(q/np.linalg.norm(q))
def rot(axis, deg):
    ax = unit(axis); a = np.radians(deg); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K
T0, Q0 = T[0].copy(), Q[0].copy()
W0 = fk(T0, Q0, par)
up = np.array([0, 1.0, 0]); fwd = np.array([0, 0, 1.0]); lat = np.array([1.0, 0, 0])
# hands held where they grip the bar
hands = {sd: (W0[I[sd+'Hand']][:3,3].copy(), W0[I[sd+'Hand']][:3,:3].copy()) for sd in ('Left', 'Right')}
if KIND == 'chinup':
    # palms toward him: each hand turned half way round about the vertical through its grip, a little narrower
    for sd, sx in (('Left', 1), ('Right', -1)):
        js = [I['%sHand%s%d' % (sd, n, k)] for n in ('Index','Middle','Ring','Pinky') for k in (1,2,3)]
        P = skin(T0, Q0, par, world, d['V'], d['ji'], d['jw']); g = P[np.isin(d['ji'][:,0], js)].mean(0)
        g = g - lat*sx*0.07
        p, R = hands[sd]; Ry = rot(up, 180)
        hands[sd] = (g + Ry @ (p + (-lat*sx*0.07) - g), Ry @ R)
P0 = skin(T0, Q0, par, world, d['V'], d['ji'], d['jw'])
dom = np.array([n.replace('mixamorig_','') for n in np.array(names)[d['ji'][:,0]]])
chin = P0[dom == 'Head'][:,1].min()
RISE = bar_y + float(os.environ.get('OVER', '0.01')) - chin                                   # chin just over the bar
print('rise for chin over the bar: %.3f m' % RISE)

def timing():
    if KIND == 'negative':
        seq = [1.0]*10 + [1 - smooth(k/90) for k in range(90)] + [0.0]*10 + [smooth(k/16) for k in range(16)] + [1.0]*4
    elif KIND == 'scapular':
        seq = [0.0]*10 + [smooth(k/15) for k in range(15)] + [1.0]*10 + [1 - smooth(k/20) for k in range(20)] + [0.0]*5
    else:
        seq = [0.0]*10 + [smooth(k/25) for k in range(25)] + [1.0]*8 + [1 - smooth(k/33) for k in range(33)] + [0.0]*9
    return seq
S = timing(); NF = len(S)
T = np.repeat(T0[None], NF, 0); Q = np.repeat(Q0[None], NF, 0)
hip0 = W0[I['Hips']][:3,3]
LEAN = float(os.environ.get('LEAN', '12' if KIND == 'chinup' else '14')); BACK = float(os.environ.get('BACK', '0.17' if KIND == 'chinup' else '0.13'))
for f, s in enumerate(S):
    if KIND in ('pullup', 'chinup', 'negative'):
        R = rot(lat, -LEAN*s)                                 # leaning back as he rises, chest to the bar
        T[f][0] = hip0 + R @ (T0[0] - hip0) + up*RISE*s - fwd*BACK*s
        Q[f][0] = mq(R @ qm(Q0[0]))
    elif KIND == 'scapular':
        T[f][0] = T0[0] + up*0.055*s
        for sd in ('Left', 'Right'):                          # shoulder blades down: the arm joints stay where they were
            W = fk(T[f], Q[f], par); c = W[I[sd+'Shoulder']][:3,3]; a = W[I[sd+'Arm']][:3,3]
            set_world_rot(T[f], Q[f], par, I[sd+'Shoulder'], fromto(a - c, W0[I[sd+'Arm']][:3,3] - c) @ W[I[sd+'Shoulder']][:3,:3])
    else:
        R = rot(lat, (6 if KIND == 'kneeraise' else 9)*s)     # hips tip back a little as the legs come up
        T[f][0] = hip0 + R @ (T0[0] - hip0); Q[f][0] = mq(R @ qm(Q0[0]))
        W = fk(T[f], Q[f], par)
        for sd in ('Left', 'Right'):
            hp = W[I[sd+'UpLeg']][:3,3]
            lu = np.linalg.norm(world[I[sd+'Leg']][:3,3]-world[I[sd+'UpLeg']][:3,3]); ll = np.linalg.norm(world[I[sd+'Foot']][:3,3]-world[I[sd+'Leg']][:3,3])
            a0 = W0[I[sd+'Foot']][:3,3] - W0[I[sd+'UpLeg']][:3,3]
            if KIND == 'kneeraise':
                knee = hp + unit(fwd*1.0 + up*0.08)*lu
                top = knee + unit(-up + fwd*0.15)*ll*0.98
                tgt = hp + a0*(1-s) + (top - hp)*s
                pole = unit(fwd*1.0 + up*0.4)
            else:
                r = np.radians(88*s); L = (lu + ll)*0.985
                dirv = unit(-up*np.cos(r) + fwd*np.sin(r))
                tgt = hp + unit(a0*(1-s) + dirv*L*s)*L
                pole = fwd + up*0.3
            lift.leg(d, T[f], Q[f], sd, tgt, pole)
            # the foot keeps the same relaxed angle to the shin as in the plain hang
            Wf = fk(T[f], Q[f], par)
            Rshin = Wf[I[sd+'Leg']][:3,:3] @ W0[I[sd+'Leg']][:3,:3].T
            set_world_rot(T[f], Q[f], par, I[sd+'Foot'], Rshin @ W0[I[sd+'Foot']][:3,:3])
    if KIND == 'chinup':
        # eyes forward: neck and head straight up from his chest (the hang has them tipped back to look at the bar)
        # ...only once his face is above the bar; on the way past it he tips his head back, as people do
        k_top = smooth(np.clip((s - 0.75)/0.25, 0, 1))
        for n, k in (('Neck', 0.7), ('Head', 1.0)):
            W = fk(T[f], Q[f], par); Rc = W[I['Spine2']][:3,:3] @ world[I['Spine2']][:3,:3].T
            want = Rc @ world[I[n]][:3,:3]; cur = W[I[n]][:3,:3]
            set_world_rot(T[f], Q[f], par, I[n], mix_rot(cur, want, k*k_top))
    for sd, sx in (('Left', 1), ('Right', -1)):
        p, R = hands[sd]
        pole = -up*0.6 + lat*sx*1.0 - fwd*0.2 if KIND != 'chinup' else -up*0.8 + lat*sx*0.4 + fwd*0.5
        lift.reach(d, T[f], Q[f], sd, p, pole)
        if KIND == 'chinup':   # the forearm turns with the hand (palms toward him), so the skin doesn't twist
            thumb = R @ world[I[sd+'Hand']][:3,:3].T @ (world[I[sd+'HandIndex1']][:3,3] - world[I[sd+'HandPinky1']][:3,3])
            lift.roll_forearm(d, T[f], Q[f], sd, thumb, share=0.75)
        set_world_rot(T[f], Q[f], par, I[sd+'Hand'], R)
bells = []
props = [dict(e) for e in extras]
if __name__ == '__main__':
    W = fk(T[0], Q[0], par)
    miss = max(np.linalg.norm(fk(T[f], Q[f], par)[I[sd+'Hand']][:3,3] - hands[sd][0]) for f in range(0, NF, 5) for sd in ('Left', 'Right'))
    print('hands stay on the bar within %.3f m' % miss)
    # head and chest against the bar
    bar_line = lambda P: np.hypot(P[:,1] - bar_y, P[:,2] - bar_z)
    worst = 9; low = 9
    for f in range(0, NF, 3):
        P = skin(T[f], Q[f], par, world, d['V'], d['ji'], d['jw'])
        body = ~np.array([('Hand' in n) or ('ForeArm' in n) for n in dom]) & (np.abs(P[:,0]) < 0.5)
        worst = min(worst, bar_line(P[body]).min()); low = min(low, P[:,1].min())
    print('closest body to the bar centre %.3f m (bar radius 0.016); lowest body point %.3f' % (worst, low))
    if os.environ.get('VIEW'):
        k = int(np.argmax(S)); fr = [0, k//2, k] if KIND != 'negative' else [0, 40, 99]
        lift.view(d, T, Q, props, fr, ([[2.6,1.4,0.6],[0,1.3,0]], [[0.9,1.5,2.8],[0,1.3,0]]), 'pull.png', W=220, H=300)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, props); print('written', NF, 'frames')
