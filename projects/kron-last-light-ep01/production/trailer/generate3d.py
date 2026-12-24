"""Picture to 3D shape with TripoSG (MIT) on the CPU. generate3d.py OUT STEPS TOKENS name=image..."""
import sys,time,types,os
S=os.environ['KRON_WORK'].rstrip('/')+'/'   # holds tsg/ (TripoSG checkout) and w/tsg/ (its weights); sys.path.insert(0,S+'tsg')
import numpy as np,torch,trimesh,cv2
from PIL import Image
torch.set_num_threads(4)
from triposg.pipelines.pipeline_triposg import TripoSGPipeline
out,steps,tok=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); os.makedirs(out,exist_ok=True)
t=time.time(); pipe=TripoSGPipeline.from_pretrained(S+'w/tsg',torch_dtype=torch.bfloat16); print('load',time.time()-t,flush=True)
pipe.vae.to(torch.float32)
def prep(f):
    i=cv2.imread(f,-1); i=cv2.resize(i,None,fx=1200/i.shape[0],fy=1200/i.shape[0],interpolation=cv2.INTER_AREA); a=i[...,3:]/255.
    y,x=np.where(a[...,0]>.05); i,a=i[y.min():y.max()+1,x.min():x.max()+1],a[y.min():y.max()+1,x.min():x.max()+1]
    h,w=a.shape[:2]; n=int(max(h,w)*1.2); c=np.full((n,n,3),255.); c[(n-h)//2:(n-h)//2+h,(n-w)//2:(n-w)//2+w]=i[...,2::-1]*a+255*(1-a)
    return Image.fromarray(c.astype(np.uint8))
pipe.vae.to(torch.bfloat16)
from scipy.ndimage import binary_dilation,zoom
from skimage import measure
import triposg.pipelines.pipeline_triposg as PP
PP.hierarchical_extract_geometry=lambda *a,**k:[(np.zeros((3,3),'f4'),np.array([[0,1,2]]))]
def field(z,p):
    out=[];kv=None
    z=pipe.vae.post_quant(z.to(torch.bfloat16)) if 0 else z.to(torch.bfloat16)
    if kv is None:
        h=pipe.vae.post_quant(z)
        for b in pipe.vae.decoder.blocks[:-1]: h=b(h)
    d=pipe.vae.decoder
    for q in torch.split(torch.from_numpy(p),8000):
        q=pipe.vae.embedder(q[None].float()).to(torch.bfloat16)
        out.append(-d.proj_out(d.norm_out(d.blocks[-1](d.proj_query(q),encoder_hidden_states=h)))[0,:,0].float())
    return torch.cat(out).numpy()
def surface(z,N=384,B=1.005):
    from scipy.ndimage import map_coordinates
    def grid(n): return np.stack(np.meshgrid(*[np.arange(n)]*3,indexing='ij'),-1).reshape(-1,3)
    up=lambda a: map_coordinates(a,np.stack(np.meshgrid(*[np.linspace(0,a.shape[0]-1,a.shape[0]*2-1)]*3,indexing='ij'),0),order=1)
    n=N//8+1; t0=time.time(); f=field(z,(grid(n)*16*B/N-B).astype('f4')).reshape(n,n,n); print('coarse',np.percentile(f,(1,5,20,50)).round(1),round(time.time()-t0,1),flush=True)
    n=N//8; thr=np.percentile(f,50)*.75
    for lev in range(3):
        n*=2; near=f<thr if lev==0 else None                # everything not clearly empty, so thin blades are found
        sg=f<1; sh=binary_dilation(sg,iterations=1)&binary_dilation(~sg,iterations=1)
        k=(binary_dilation(near)&~(binary_dilation(f>thr*-1)==0)) if lev==0 else sh
        f=up(f).astype('f4'); c=np.argwhere(up(k.astype('f4'))>.3); print('level',n,len(c),round(time.time()-t0),flush=True)
        f[tuple(c.T)]=field(z,(c*2*B/n-B).astype('f4'))
    v,q,_,_=measure.marching_cubes(-f,-1.); return v/n*2*B-B,q
with torch.no_grad():
    for a in sys.argv[4:]:
        n,f=a.split('='); t=time.time(); L=f'{out}/{n}.pt'
        if not os.path.exists(L):
            keep={}
            pipe(image=prep(f),generator=torch.Generator().manual_seed(int(os.environ.get('SEED','42'))),num_inference_steps=steps,guidance_scale=7.,num_tokens=tok,callback_on_step_end=lambda p,i,tt,k:(keep.update(k),k)[1]); torch.save(keep['latents'],L); print(n,'latents',round(time.time()-t),flush=True)
        v,q=surface(torch.load(L)); m=trimesh.Trimesh(v,q[:,::-1],process=False); m.export(f'{out}/{n}.ply'); print(n,len(m.faces),round(time.time()-t),'s',flush=True)
