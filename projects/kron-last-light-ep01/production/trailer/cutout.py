"""Cut the painted weapons out of their plain background.  Run in $KRON_WORK/fx after upscale.py."""
import cv2, numpy as np
for n in ('sword_d','twin_e','trident_f','javelin_d','hammer_d'):
    i=cv2.imread(f'u/{n}.png').astype(np.float32); h,w=i.shape[:2]
    s=cv2.resize(i,(w//4,h//4),interpolation=cv2.INTER_AREA); hh,ww=s.shape[:2]; yy,xx=np.mgrid[:hh,:ww]/np.array([hh,ww]).reshape(2,1,1)
    e=np.zeros((hh,ww),bool); e[:12]=e[-12:]=1; e[:,:12]=e[:,-12:]=1; X=np.stack([np.ones_like(xx),xx,yy,xx*yy],-1); bg=X@np.linalg.lstsq(X[e],s[e],rcond=None)[0]
    d=np.abs(s-bg).max(-1); lin=s.max(-1)<95                                            # the ink outline closes the shape
    m=(d>16).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    k,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    # fill small holes; the space inside the twin blade ring stays open
    k,l,st,_=cv2.connectedComponentsWithStats(1-m,connectivity=4)
    for j in range(1,k):
        if st[j,4]<(3000 if n=='twin_e' else 10**9) and not (st[j,0]==0 or st[j,1]==0): m[l==j]=1
    a=cv2.resize(cv2.erode(m,np.ones((3,3),np.uint8)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); a=np.clip((cv2.GaussianBlur(a,(0,0),2)-.35)/.4,0,1)
    y,x=np.where(a>.5); y0,y1,x0,x1=y.min(),y.max()+1,x.min(),x.max()+1
    o=np.dstack([i,a*255])[y0:y1,x0:x1]; cv2.imwrite(f'u/{n}_cut.png',o.astype(np.uint8)); print(n,o.shape)
