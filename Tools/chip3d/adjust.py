import numpy as np
def qm(q):
    w,x,y,z=q; return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def mq(R):
    t=np.trace(R)
    if t>0:
        s=np.sqrt(t+1)*2; q=[s/4,(R[2,1]-R[1,2])/s,(R[0,2]-R[2,0])/s,(R[1,0]-R[0,1])/s]
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]:
        s=np.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; q=[(R[2,1]-R[1,2])/s,s/4,(R[0,1]+R[1,0])/s,(R[0,2]+R[2,0])/s]
    elif R[1,1]>R[2,2]:
        s=np.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; q=[(R[0,2]-R[2,0])/s,(R[0,1]+R[1,0])/s,s/4,(R[1,2]+R[2,1])/s]
    else:
        s=np.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; q=[(R[1,0]-R[0,1])/s,(R[0,2]+R[2,0])/s,(R[1,2]+R[2,1])/s,s/4]
    q=np.array(q); return q/np.linalg.norm(q)
def fromto(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=np.dot(a,b)
    if c<-0.9999: return -np.eye(3)
    K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
    return np.eye(3)+K+K@K/(1+c)
def rotx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def slerp(a,b,t):
    d=(a*b).sum(-1,keepdims=True); b=np.where(d<0,-b,b)
    out=a*(1-t)+b*t; return out/np.linalg.norm(out,axis=-1,keepdims=True)
def fk(T,Q,par):
    W=[]
    for i in range(len(par)):
        L=np.eye(4); L[:3,:3]=qm(Q[i]); L[:3,3]=T[i]
        W.append(L if par[i]<0 else W[par[i]]@L)
    return W
def skin(T,Q,par,world,V,ji,jw):
    W=fk(T,Q,par)
    M=np.array([W[i]@np.linalg.inv(world[i]) for i in range(len(par))])
    Vh=np.c_[V,np.ones(len(V))]; out=np.zeros((len(V),3))
    for k in range(ji.shape[1]):
        out+=jw[:,k:k+1]*np.einsum('nij,nj->ni',M[ji[:,k]],Vh)[:,:3]
    return out
def flatten_hands(T,Q,par,names):
    idx={n.replace('mixamorig_',''):i for i,n in enumerate(names)}
    for side in ('Left','Right'):
        chain=[side+'Hand']+[side+'HandIndex%d'%k for k in (1,2,3)]
        for k,j in enumerate(chain):
            i=idx[j]; child=idx[side+'HandIndex%d'%(k+1)]
            W=fk(T,Q,par); Rw=W[i][:3,:3]
            d=Rw@T[child]; flat=np.array([d[0],0,d[2]])
            flat=flat/np.linalg.norm(flat)+np.array([0,-0.08 if k else 0.0,0])
            Rn=fromto(d,flat)@Rw
            Rp=W[par[i]][:3,:3]
            Q[i]=mq(Rp.T@Rn)
def fix(T,Q,par,world,V,ji,jw,names,clear=0.012):
    nf=len(T); top=int(np.argmax(T[:,0,1]))
    nm=[names[j] for j in ji[:,0]]
    hand=np.array([('Hand' in n) for n in nm])
    foot=np.array([('Foot' in n or 'Toe' in n) for n in nm])
    body=np.array([any(k in n for k in('Spine','Neck','Head','Hips','Shoulder')) for n in nm])
    def run(s):
        T2=T.copy(); Q2=Q.copy(); low=[]
        for f in range(nf):
            Q2[f]=slerp(Q[top],Q[f],s); T2[f]=T[top]*(1-s)+T[f]*s
            flatten_hands(T2[f],Q2[f],par,names)
            for _ in range(3):
                P=skin(T2[f],Q2[f],par,world,V,ji,jw)
                T2[f,0,1]-=P[hand,1].min()          # hands on the floor
                P=skin(T2[f],Q2[f],par,world,V,ji,jw)
                hz=P[hand,2].mean(); fz=P[foot,2].mean(); fy=P[foot,1].min()
                ang=np.arctan2(fy, hz-fz)             # tip about the hands so the shoes come down
                R=rotx(-ang) if hz>fz else rotx(ang)
                piv=np.array([0,0,hz])
                Rr=qm(Q2[f,0]); T2[f,0]=R@(T2[f,0]-piv)+piv; Q2[f,0]=mq(R@Rr)
            P=skin(T2[f],Q2[f],par,world,V,ji,jw)
            low.append((P[body,1].min(), P[hand,1].min(), P[foot,1].min()))
        low=np.array(low)
        return T2,Q2,low
    s=1.0
    while True:
        T2,Q2,low=run(s)
        print('depth %.2f  chest/face low %.3f  hands %.3f..%.3f  feet %.3f..%.3f'%(s,low[:,0].min(),low[:,1].min(),low[:,1].max(),low[:,2].min(),low[:,2].max()))
        if low[:,0].min()>=clear or s<=0.3: return T2,Q2
        s-=0.05

def set_world_rot(T,Q,par,i,Rn):
    W=fk(T,Q,par); Rp=W[par[i]][:3,:3] if par[i]>=0 else np.eye(3)
    Q[i]=mq(Rp.T@Rn)
def plant(T,Q,par,world,V,ji,jw,names):
    """Pin both hands: one flat, palm-down pose per hand, the same every frame; arms reach it by two-bone IK."""
    nf=len(T); top=int(np.argmax(T[:,0,1]))
    idx={n.replace('mixamorig_',''):i for i,n in enumerate(names)}
    targets={}
    for side,sx in (('Left',1),('Right',-1)):
        h=idx[side+'Hand']; f1,f2,f3=(idx[side+'HandIndex%d'%k] for k in (1,2,3))
        # palm normal at bind, from the hand-weighted vertices; palms face the body at rest
        Rb=world[h][:3,:3]; fingers_b=world[f1][:3,3]-world[h][:3,3]
        fl=Rb.T@fingers_b; fl/=np.linalg.norm(fl)
        # roll the hand about its finger axis to the angle where it's thinnest top-to-bottom (flat);
        # of the two flat rolls, the palm side is the one facing his thigh at rest
        mask=np.isin(ji[:,0],[h,f1,f2,f3]); Vh=V[mask]-world[h][:3,3]
        medial=Rb.T@np.array([-sx,0,0.0]); medial-=np.dot(medial,fl)*fl; medial/=np.linalg.norm(medial)
        side_l=np.cross(fl,medial)
        best=None
        for deg in range(0,360,2):
            a=np.radians(deg); nl=medial*np.cos(a)+side_l*np.sin(a)
            nw=Rb@nl; thick=np.ptp(Vh@nw)
            score=thick+0.002*(1-np.cos(a))   # prefer the roll nearest the thigh-facing guess
            if best is None or score<best[0]: best=(score,nl,deg,thick)
        nl=best[1]; print(side,'palm roll %d deg, hand thickness %.3f m'%(best[2],best[3]))
        # desired world frame at the top frame: palm down, fingers along the floor in the recorded heading
        W=fk(T[top],Q[top],par)
        fw=W[f1][:3,3]-W[h][:3,3]; fw[1]=0; fw/=np.linalg.norm(fw)
        A=np.c_[fl,nl,np.cross(fl,nl)]; B=np.c_[fw,[0,-1,0],np.cross(fw,[0,-1,0])]
        Rh=B@A.T
        # straight fingers: each finger bone along the hand's forward direction, in the palm plane
        Tt=T[top].copy(); Qt=Q[top].copy()
        set_world_rot(Tt,Qt,par,h,Rh)
        fr={}; allj=[h]
        for fname in ('Index','Middle','Ring','Pinky'):
            if side+'Hand%s1'%fname not in idx: continue
            ch=[idx[side+'Hand%s%d'%(fname,k)] for k in (1,2,3,4)]
            # each finger lies flat along its own direction across the floor (spread as modelled)
            for a,b in zip(ch[:3],ch[1:]):
                Wt=fk(Tt,Qt,par); Rw=Wt[a][:3,:3]; dv=Rw@Tt[b]; flat=np.array([dv[0],0,dv[2]])
                if np.linalg.norm(flat)<1e-6: flat=fw.copy()
                flat=flat/np.linalg.norm(flat)+np.array([0,-0.03,0])
                set_world_rot(Tt,Qt,par,a,fromto(dv,flat)@Rw)
            allj+=ch
        Wt=fk(Tt,Qt,par)
        for j in allj[1:]:
            if not names[j].endswith('4'): fr[j]=Wt[j][:3,:3]
        # drop the wrist so the lowest point of the hand touches the floor
        thumb=[idx[side+'HandThumb%d'%k] for k in (1,2,3,4) if side+'HandThumb%d'%k in idx]
        P=skin(Tt,Qt,par,world,V,ji,jw); m=np.isin(ji[:,0],allj+thumb)
        wrist=Wt[h][:3,3].copy(); wrist[1]-=P[m,1].min()
        targets[side]=(wrist,Rh,fr,idx[side+'Arm'],idx[side+'ForeArm'],h)
    nmv=[names[j] for j in ji[:,0]]
    foot=np.array([('Foot' in n or 'Toe' in n) for n in nmv])
    for f in range(nf):
        # if a planted hand is out of reach, tip the body down about the shoes until both arms reach
        for _ in range(20):
            W=fk(T[f],Q[f],par); over=0
            for side,(tw,Rh,fr,a,b,h) in targets.items():
                reach=np.linalg.norm(W[b][:3,3]-W[a][:3,3])+np.linalg.norm(W[h][:3,3]-W[b][:3,3])
                over=max(over,np.linalg.norm(tw-W[a][:3,3])-reach*0.995)
            if over<=0.0005: break
            P=skin(T[f],Q[f],par,world,V,ji,jw); fz=P[foot,2].mean()
            sh=(W[targets['Left'][3]][:3,3]+W[targets['Right'][3]][:3,3])/2
            ang=over/max(sh[2]-fz,0.1)
            R=rotx(ang if sh[2]>fz else -ang); piv=np.array([0,0,fz])
            T[f,0]=R@(T[f,0]-piv)+piv; Q[f,0]=mq(R@qm(Q[f,0]))
        for side,(tw,Rh,fr,a,b,h) in targets.items():
            W=fk(T[f],Q[f],par); S=W[a][:3,3]; E=W[b][:3,3]; Wr=W[h][:3,3]
            la=np.linalg.norm(E-S); lb=np.linalg.norm(Wr-E)
            d=tw-S; dl=min(np.linalg.norm(d),la+lb-1e-4); dn=d/np.linalg.norm(d)
            pole=E-S; pole-=np.dot(pole,dn)*dn; pole/=np.linalg.norm(pole)
            x=(la*la-lb*lb+dl*dl)/(2*dl); y=np.sqrt(max(la*la-x*x,0))
            E2=S+dn*x+pole*y
            set_world_rot(T[f],Q[f],par,a,fromto(E-S,E2-S)@W[a][:3,:3])
            W=fk(T[f],Q[f],par)
            set_world_rot(T[f],Q[f],par,b,fromto(W[h][:3,3]-W[b][:3,3],tw-W[b][:3,3])@W[b][:3,:3])
            set_world_rot(T[f],Q[f],par,h,Rh)
            for j,R in fr.items(): set_world_rot(T[f],Q[f],par,j,R)
    # report drift
    for side,(tw,Rh,fr,a,b,h) in targets.items():
        e=[np.linalg.norm(fk(T[f],Q[f],par)[h][:3,3]-tw) for f in range(nf)]
        print(side,'wrist target',np.round(tw,3),'max miss %.4f m'%max(e))
    nmv=[names[j] for j in ji[:,0]]
    body=np.array([any(k in n for k in('Spine','Neck','Head','Hips','Shoulder')) for n in nmv])
    hand=np.array([('Hand' in n) for n in nmv])
    lo=[skin(T[f],Q[f],par,world,V,ji,jw) for f in range(nf)]
    print('after planting: chest low %.3f  hands %.3f..%.3f  feet %.3f..%.3f'%(min(P[body,1].min() for P in lo),min(P[hand,1].min() for P in lo),max(P[hand,1].min() for P in lo),min(P[foot,1].min() for P in lo),max(P[foot,1].min() for P in lo)))
    return T,Q

def flatten_mesh(T,Q,par,world,V,ji,jw,names,k_fingers=0.55):
    """Reshape the planted hands in the mesh itself: squash the modelled finger curl down onto the floor.
    Only vertices driven entirely by the hand and finger bones (which don't move during the rep)."""
    idx={n.replace('mixamorig_',''):i for i,n in enumerate(names)}
    W=fk(T[0],Q[0],par)
    M=np.array([W[i]@np.linalg.inv(world[i]) for i in range(len(par))])
    V=V.copy()
    for side in ('Left','Right'):
        js=[idx[side+'Hand']]+[idx[side+'HandIndex%d'%k] for k in (1,2,3,4)]
        onhand=np.isin(ji,js); wsum=(jw*onhand).sum(1)
        sel=np.where(wsum>0.98)[0]
        wrist=W[idx[side+'Hand']][:3,3]; fw=W[idx[side+'HandIndex1']][:3,3]-wrist; fw[1]=0; fw/=np.linalg.norm(fw)
        for v in sel:
            Mv=sum(jw[v,k]*M[ji[v,k]] for k in range(ji.shape[1]))
            p=(Mv@np.r_[V[v],1])[:3]
            t=(p-wrist)@fw
            s=np.clip((t-0.02)/0.07,0,1); s=s*s*(3-2*s)
            k=1-(1-k_fingers)*s
            p=p.copy(); p[1]*=k
            p+=fw*0.12*s*max(t-0.02,0)      # let the uncurled fingers reach a little further
            V[v]=(np.linalg.inv(Mv)@np.r_[p,1])[:3]
        print(side,'reshaped',len(sel),'hand vertices')
    return V
