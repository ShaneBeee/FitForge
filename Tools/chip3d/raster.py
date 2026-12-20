import numpy as np
def render(P, tris, col, eye, target, W=480, H=320, fov=30, floor=True):
    f=target-eye; f/=np.linalg.norm(f); r=np.cross(f,[0,1,0]); r/=np.linalg.norm(r); u=np.cross(r,f)
    rel=P-eye; x=rel@r; y=rel@u; z=rel@f
    s=(H/2)/np.tan(np.radians(fov/2)); px=W/2+x/z*s; py=H/2-y/z*s
    img=np.full((H,W,3),245.0); zb=np.full((H,W),1e9)
    if floor:
        # floor colour where ray hits y=0
        yy,xx=np.mgrid[0:H,0:W]; d=(f[None,None]*s+r[None,None]*(xx[...,None]-W/2)-u[None,None]*(yy[...,None]-H/2))
        t=-eye[1]/np.where(d[...,1]<-1e-6,d[...,1],np.nan); hit=np.isfinite(t)&(t>0)
        img[hit]=[222,240,234]; zb[hit]=(t*np.einsum('ijk,k->ij',d,f))[hit]*1.0001
    L=np.array([0.4,1,0.5]); L/=np.linalg.norm(L)
    for a,b,c in tris:
        n=np.cross(P[b]-P[a],P[c]-P[a]); nn=np.linalg.norm(n)
        if nn==0: continue
        n/=nn; sh=0.45+0.55*abs(n@L)
        xs=np.array([px[a],px[b],px[c]]); ys=np.array([py[a],py[b],py[c]]); zs=np.array([z[a],z[b],z[c]])
        if (zs<=0).any(): continue
        x0,x1=int(max(xs.min(),0)),int(min(xs.max()+1,W)); y0,y1=int(max(ys.min(),0)),int(min(ys.max()+1,H))
        if x0>=x1 or y0>=y1: continue
        yy,xx=np.mgrid[y0:y1,x0:x1]+0.5
        d=(ys[1]-ys[2])*(xs[0]-xs[2])+(xs[2]-xs[1])*(ys[0]-ys[2])
        if abs(d)<1e-9: continue
        w0=((ys[1]-ys[2])*(xx-xs[2])+(xs[2]-xs[1])*(yy-ys[2]))/d
        w1=((ys[2]-ys[0])*(xx-xs[2])+(xs[0]-xs[2])*(yy-ys[2]))/d
        w2=1-w0-w1; m=(w0>=0)&(w1>=0)&(w2>=0)
        zz=w0*zs[0]+w1*zs[1]+w2*zs[2]
        sub=zb[y0:y1,x0:x1]; mm=m&(zz<sub)
        sub[mm]=zz[mm]; img[y0:y1,x0:x1][mm]=col[a]*sh
    return img.clip(0,255).astype(np.uint8)
