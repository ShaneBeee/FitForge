"""Frame each demo's camera so every frame of the animation (body and props) fits the card.
Keeps each demo's viewing direction; solves for the look-at point and distance with the app's
38-degree vertical field of view on a 1.25-wide card, plus a margin."""
import os, sys, json, numpy as np
sys.path.insert(0, '/home/claude/fbx')
from adjust import skin
FOV = np.radians(38); ASPECT = 1.25; MARGIN = 1.12

def points(d, T, Q, extras=(), static=(), stride=4, sub=7):
    import lift
    pts = []
    for f in range(0, len(T), stride):
        P = skin(T[f], Q[f], d['par'], d['world'], d['V'], d['ji'], d['jw'])[::sub]
        pts.append(P)
        if extras: pts += [w[::sub] for w in lift.world_extras(d, T[f], Q[f], list(extras))]
    pts += [np.asarray(s)[::sub] for s in static]
    return np.vstack(pts)

def fit(P, frm, at):
    f = np.asarray(at, float) - np.asarray(frm, float); f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1.0, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    tv = np.tan(FOV/2)/MARGIN; th = tv*ASPECT
    c = P.mean(0)
    for _ in range(6):
        def ok(D):
            cam = c - f*D; q = P - cam; z = q @ f
            return (z > 0.05).all() and (np.abs(q @ u)/z <= tv).all() and (np.abs(q @ r)/z <= th).all()
        lo, hi = 0.3, 20.0
        for _ in range(40):
            mid = (lo+hi)/2
            if ok(mid): hi = mid
            else: lo = mid
        D = hi; cam = c - f*D; q = P - cam; z = q @ f
        x = (q @ r)/z; y = (q @ u)/z
        c = c + r*((x.max()+x.min())/2)*D + u*((y.max()+y.min())/2)*D   # centre the picture
    cam = c - f*D
    return cam.round(2).tolist(), c.round(2).tolist()
