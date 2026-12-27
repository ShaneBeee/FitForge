import os, sys, json, numpy as np
sys.path.insert(0,'/home/claude/fbx')
import fit
which = sys.argv[1]; cam = json.loads(sys.argv[2])
if which in ('squat','goblet'):
    os.environ.update(FWD='0.30', DOWN='0.06')
    exec(open('goblet.py').read().replace("if __name__ == '__main__':","if False:"))
    P = fit.points(d, T_bw, Q_bw) if which == 'squat' else fit.points(d, T, Q, [dumbbell])
elif which == 'hang':
    exec(open('hang.py').read().replace("if __name__ == '__main__':","if False:"))
    P = fit.points(d, T, Q, static=[steel[0], black[0]])
else:
    script, env = which.split(':'); 
    for kv in filter(None, env.split(',')): k, v = kv.split('='); os.environ[k] = v
    exec(open(script).read().replace("if __name__ == '__main__':","if False:"))
    props_ = globals().get('props', [])
    P = fit.points(d, T, Q, bells, static=[p['V'] for p in props_])
print('RESULT', which, fit.fit(P, cam[0], cam[1]))
