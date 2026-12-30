"""Lying dumbbell arm work, reusing the press set-ups (body, legs, bench) and redoing the arms.
KIND = fly (flat bench, press.py KIND=bench) | inclinefly (incline bench, incline.py KIND=incline)
| skull (floor skull crusher, press.py KIND=floor)."""
import os, sys, numpy as np
sys.path.insert(0, '/home/claude/fbx')
KIND = os.environ.get('KIND', 'fly'); MY_KIND = KIND
SRC = {'fly': ('press.py', 'bench'), 'inclinefly': ('incline.py', 'incline'), 'skull': ('press.py', 'floor')}[KIND]
os.environ['KIND'] = SRC[1]
src = open('/home/claude/fbx/' + SRC[0]).read()
exec(src[:src.index("if __name__ == " + "'__main__':")])
KIND = MY_KIND; os.environ['KIND'] = KIND
import lift
from lift import unit, smooth
from adjust import fk, skin
if SRC[0] == 'press.py':
    nrm = up; tohead = -feet_dir; tofeet = feet_dir
props = [p for p in props]
la = np.linalg.norm(world[I['LeftForeArm']][:3,3]-world[I['LeftArm']][:3,3])
lb = np.linalg.norm(world[I['LeftHand']][:3,3]-world[I['LeftForeArm']][:3,3])
NF = 80
def phase(f):            # 0 = arms up over his chest, 1 = the stretched position (arms open / dumbbells lowered)
    if f < 8: return 0.0
    if f < 40: return smooth((f-8)/32)
    if f < 46: return 1.0
    if f < 72: return 1 - smooth((f-46)/26)
    return 0.0
T = np.repeat(T[0:1], NF, 0); Q = np.repeat(Q[0:1], NF, 0)
UPDIR = unit(nrm*0.55 + np.array([0, 1.0, 0])*0.45) if KIND == 'inclinefly' else nrm
for f in range(NF):
    s = phase(f)
    for side, sx in (('Left', 1), ('Right', -1)):
        S = fk(T[f], Q[f], par)[I[side+'Arm']][:3,3]
        if KIND in ('fly', 'inclinefly'):
            top = unit(UPDIR - lat*sx*0.05)
            wide = unit(lat*sx*1.0 - nrm*float(os.environ.get('DROP', '0.12')) + tofeet*0.12)
            a = np.arccos(np.clip(np.dot(top, wide), -1, 1)); t = s
            dirv = (np.sin((1-t)*a)*top + np.sin(t*a)*wide)/np.sin(a)          # arc from over his chest out to the side
            target = S + dirv*(la + lb)*(0.97 - 0.06*np.sin(np.pi*min(1, t*1.2)))  # soft elbows, a little more bend in the arc
            pole = -nrm*0.5 + lat*sx*0.3 + tofeet*0.6
            thumb = tohead                                                     # palms facing each other
        else:
            b = np.radians(float(os.environ.get('TILT', '10')))
            udir = unit(nrm*np.cos(b) + tohead*np.sin(b) + lat*sx*0.06)    # upper arm still, tipped a little toward his head
            E = S + udir*la
            r = np.radians(float(os.environ.get('BEND', '92'))*s)              # forearm folds toward his forehead
            fdir = unit(udir*np.cos(r) + unit(tohead - np.dot(tohead, udir)*udir)*np.sin(r))
            target = E + fdir*lb*0.98
            pole = -unit(tohead - np.dot(tohead, udir)*udir)                    # elbow always points away from his head (up toward the ceiling)
            thumb = unit(np.cross(fdir, lat*sx) if False else (unit(tohead - np.dot(tohead, udir)*udir)*np.cos(r) - udir*np.sin(r)))
        lift.reach(d, T[f], Q[f], side, target, pole)
        lift.orient_hand(d, T[f], Q[f], side, lift.forearm(d, T[f], Q[f], side), thumb)
bells = lift.dumbbells(d)
if __name__ == '__main__':
    lift.check(d, T, Q, bells)
    if os.environ.get('VIEW'):
        cam = ([[2.4,1.3,0.2],[0,0.7,-0.2]], [[0.3,2.0,0.9],[0,0.6,-0.2]]) if KIND != 'skull' else ([[2.2,0.9,-0.3],[0,0.35,-0.3]], [[0.4,1.6,0.6],[0,0.3,-0.3]])
        lift.view(d, T, Q, bells + props, (0, 24, 42), cam, 'lying.png', W=240, H=220)
    if os.environ.get('WRITE'): rigio.write(os.environ['WRITE'], d, T, Q, bells + props); print('written', NF, 'frames')
