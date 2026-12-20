# Script referensi dari pembangunan v5.1/v6. Jalur file sudah disesuaikan ke repo ini.
# Basis mentah Hunyuan tidak disertakan karena 20 MB, jadi script ini tidak jalan apa adanya.
# Pakai sebagai resep part dan parameter, bukan sebagai perintah siap jalan.
import os, sys, math, json
import numpy as np
import trimesh
from PIL import Image
import fast_simplification

ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','decoded')
# Basis mentah Hunyuan tidak disertakan, lihat README.
SRC=os.path.join(ROOT,'models/hunyuan2mv-seed12345.glb')

def srgb_to_linear(c):
    c=np.clip(c,0,1)
    return np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)

def smoothstep(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def load_clean():
    g=trimesh.load(SRC,force='mesh')
    parts=g.split(only_watertight=False)
    g=max(parts,key=lambda c:len(c.faces))
    g.remove_unreferenced_vertices(); g.merge_vertices()
    return g

def warp(g):
    v=g.vertices.copy(); x,y,z=v[:,0],v[:,1],v[:,2]
    # Landmark target: sticker mouth at 0.77 of head height, v5 mouth at 0.83.
    # Compress everything below hairline/forehead, strongest in lower face.
    y2=np.where(y<0.30, 0.30+(y-0.30)*0.895, y)
    cheek=np.exp(-((y+0.35)/0.30)**2); jaw=np.exp(-((y+0.68)/0.26)**2); temple=np.exp(-((y-0.05)/0.28)**2)
    x2=x*(1.015+0.025*temple+0.075*cheek+0.065*jaw)
    # Fuller front cheeks, gentle.
    cheek_front=np.exp(-(((np.abs(x)-0.40)/0.24)**2+((y+0.38)/0.30)**2))*smoothstep(0.05,0.42,z)
    z2=z*0.965+0.028*cheek_front
    # Wider nose wings and lower bridge.
    nose=np.exp(-((x/0.17)**2+((y+0.34)/0.24)**2))*smoothstep(0.30,0.55,z)
    x2=x2+np.sign(x)*0.052*nose*(np.abs(x)/0.17)
    z2=z2+0.018*nose
    # Rounder chin: pull lowest center slightly forward and widen.
    chin=np.exp(-((x/0.34)**2+((y+0.88)/0.20)**2))
    x2=x2*(1+0.05*chin); z2=z2+0.020*chin*smoothstep(-0.1,0.35,z)
    return trimesh.Trimesh(vertices=np.column_stack([x2,y2,z2]),faces=g.faces.copy(),process=False)

def decimate(g,target_faces=140000):
    reduction=1-target_faces/len(g.faces)
    verts,faces=fast_simplification.simplify(g.vertices.astype(np.float64),g.faces.astype(np.int64),target_reduction=reduction,agg=7)
    out=trimesh.Trimesh(vertices=verts,faces=faces,process=True)
    out.remove_unreferenced_vertices(); out.merge_vertices()
    # very light smoothing to remove marching-cubes stair, preserve silhouette
    trimesh.smoothing.filter_taubin(out,lamb=0.35,nu=-0.37,iterations=2)
    return out

class Ref:
    def __init__(self,path):
        im=Image.open(path).convert('RGBA')
        self.bbox=im.getbbox(); self.im=np.asarray(im).astype(np.float32)/255
        self.h,self.w=im.size[1],im.size[0]
    def sample(self,u_norm,v_norm):
        x0,y0,x1,y1=self.bbox
        px=x0+u_norm*(x1-x0-1); py=y0+v_norm*(y1-y0-1)
        ix=np.floor(px).astype(int); iy=np.floor(py).astype(int)
        fx=px-ix; fy=py-iy
        ix0=np.clip(ix,0,self.w-1); ix1=np.clip(ix+1,0,self.w-1)
        iy0=np.clip(iy,0,self.h-1); iy1=np.clip(iy+1,0,self.h-1)
        c00=self.im[iy0,ix0]; c10=self.im[iy0,ix1]; c01=self.im[iy1,ix0]; c11=self.im[iy1,ix1]
        return (c00*(1-fx)[:,None]+c10*fx[:,None])*(1-fy)[:,None]+(c01*(1-fx)[:,None]+c11*fx[:,None])*fy[:,None]

def map_y(y):
    # mesh y to reference v, landmark warped
    xp=np.array([-0.84,-0.52,-0.27,0.01,0.18,0.36,0.99])
    fp=np.array([1.0,0.77,0.66,0.50,0.44,0.28,0.0])
    return np.interp(y,xp,fp)

def map_x(x):
    xp=np.array([-0.85,-0.72,-0.55,-0.27,0,0.27,0.55,0.72,0.85])
    fp=np.array([0.0,0.035,0.105,0.305,0.5,0.695,0.895,0.965,1.0])
    return np.interp(x,xp,fp)

def project_colors(g):
    v=g.vertices; n=g.vertex_normals
    refs={
      'front':Ref(os.path.join(ROOT,'input/depan-closed-original.png')),
      'left':Ref(os.path.join(ROOT,'input/kiri-closed-original.png')),
      'right':Ref(os.path.join(ROOT,'input/kanan-closed-original.png')),
    }
    # camera direction from object to camera; right vector in object space
    views=[]
    for name,yaw_deg,bonus in [('front',0,1.35),('left',-34,0.9),('right',34,0.9)]:
        yaw=math.radians(yaw_deg)
        d=np.array([math.sin(yaw),0,math.cos(yaw)])
        r=np.array([math.cos(yaw),0,-math.sin(yaw)])
        views.append((name,d,r,bonus))
    total=np.zeros((len(v),3)); wsum=np.zeros(len(v))
    vv=map_y(v[:,1])
    for name,d,r,bonus in views:
        u=v@r
        if name=='front': uu=map_x(u)
        else:
            # rotated projection extents, center slightly toward visible ear
            uu=np.clip(0.5+u/1.62,0,1)
        rgba=refs[name].sample(uu,vv)
        facing=np.clip(n@d,0,1)
        w=(facing**2.2)*rgba[:,3]*bonus
        if name!='front': w*=1-smoothstep(0.35,0.75,n[:,2])
        # avoid projecting front face colors onto back of skull
        w*=smoothstep(-0.55,0.25,v@d)
        total+=rgba[:,:3]*w[:,None]; wsum+=w
    projected=np.divide(total,wsum[:,None],out=np.zeros_like(total),where=wsum[:,None]>1e-6)
    # procedural fallback for back/sides
    skin=np.array([0.78,0.52,0.34]); skin_dark=np.array([0.62,0.38,0.24])
    hair=np.array([0.075,0.058,0.048]); hair_hi=np.array([0.34,0.28,0.23])
    strand=0.5+0.5*np.sin(38*v[:,0]+24*v[:,1]+18*v[:,2])
    hair_col=hair[None,:]*(0.68+0.32*strand[:,None])+hair_hi[None,:]*(0.34*strand[:,None])
    skin_col=skin[None,:]*(0.92+0.08*np.clip(n[:,1],-1,1)[:,None])
    hair_mask=smoothstep(0.34,0.44,v[:,1])
    back_hair=smoothstep(0.08,-0.22,v[:,2])*smoothstep(-0.84,-0.58,v[:,1])
    side_hair=smoothstep(0.52,0.68,np.abs(v[:,0]))*smoothstep(-0.05,0.22,v[:,1])*smoothstep(0.42,0.05,v[:,2])
    hm=np.clip(np.maximum(hair_mask,np.maximum(back_hair,side_hair)),0,1)
    fallback=skin_col*(1-hm[:,None])+hair_col*hm[:,None]
    blend=smoothstep(0.03,0.38,wsum)
    col=fallback*(1-blend[:,None])+projected*blend[:,None]
    return np.clip(col,0,1),wsum

def repaint_colors(g,col):
    v=g.vertices; n=g.vertex_normals; col=col.copy()
    x,y,z=v[:,0],v[:,1],v[:,2]
    skin=np.array([0.80,0.53,0.35]); skin_light=np.array([0.88,0.62,0.43]); skin_shadow=np.array([0.66,0.40,0.26])
    hair=np.array([0.070,0.055,0.046]); hair_hi=np.array([0.36,0.30,0.24])
    strand=0.5+0.5*np.sin(42*x+26*y+20*z+3*np.sin(18*y))
    hair_col=hair[None,:]*(0.66+0.34*strand[:,None])+hair_hi[None,:]*(0.38*strand[:,None])
    # Force hair zones, removing skin ghost patches from side projection.
    top=smoothstep(0.35,0.44,y)
    back=smoothstep(0.08,-0.24,z)*smoothstep(-0.84,-0.58,y)
    side=smoothstep(0.50,0.66,np.abs(x))*smoothstep(-0.16,0.10,y)*smoothstep(0.38,0.02,z)
    sideburn=smoothstep(0.56,0.68,np.abs(x))*smoothstep(-0.34,-0.12,y)*smoothstep(0.28,0.02,z)
    hm=np.clip(np.maximum(top,np.maximum(back,np.maximum(side,sideburn))),0,1)
    # Keep a forehead skin window in front.
    forehead=(z>0.34)&(y<0.42)&(np.abs(x)<0.54)
    hm=np.where(forehead,np.minimum(hm,smoothstep(0.38,0.46,y)),hm)
    col=col*(1-hm[:,None])+hair_col*hm[:,None]
    # Side/back skin: remove ghost facial features where not front-facing.
    side_skin=(hm<0.35)&((np.abs(x)>0.55)|(z<0.12))&(y<0.34)
    shade=0.88+0.12*np.clip(n[:,1],-1,1)
    procedural_skin=(skin[None,:]*shade[:,None])
    col=np.where(side_skin[:,None],procedural_skin,col)
    # Ears skin, slightly rosy.
    ear=(np.abs(x)>0.62)&(y>-0.55)&(y<0.02)&(z>-0.15)&(z<0.35)
    col=np.where(ear[:,None],np.array([0.78,0.48,0.32])[None,:],col)
    def ellipse(cx,cy,rx,ry):
        return ((x-cx)/rx)**2+((y-cy)/ry)**2
    front=z>0.34
    # Repaint eye sockets and brow bands; separate parts will sit here.
    for cx in [-0.27,0.27]:
        d=ellipse(cx,0.01,0.17,0.105); m=front&(d<1.4); a=(smoothstep(1.25,0.45,d)*0.92)[m]
        lid=np.array([0.84,0.57,0.39])[None,:]*(0.96+0.04*np.clip((y[m]-0.01)/0.1,-1,1)[:,None])
        col[m]=col[m]*(1-a[:,None])+lid*a[:,None]
        d=ellipse(cx,0.155,0.21,0.075); m=front&(d<1.4); a=(smoothstep(1.25,0.45,d)*0.9)[m]
        col[m]=col[m]*(1-a[:,None])+np.array([0.84,0.57,0.39])[None,:]*a[:,None]
    # Mouth base repaint, leaving subtle lip tint.
    m=front&(ellipse(0,-0.52,0.27,0.115)<1)
    lip=np.array([0.72,0.38,0.30])
    t=np.clip(1-ellipse(0,-0.52,0.27,0.115),0,1)
    col[m]=skin_light[None,:]*(1-0.55*t[m,None])+lip[None,:]*(0.55*t[m,None])
    # Clean forehead projection blotches with feathered skin.
    d=((x)/0.54)**2+((y-0.28)/0.15)**2; m=front&(d<1.5); a=(smoothstep(1.35,0.45,d)*0.72)[m]
    col[m]=col[m]*(1-a[:,None])+np.array([0.85,0.59,0.41])[None,:]*a[:,None]
    # Darken fused glasses band where projection is already dark, separate frame covers it.
    band=front&(y>-0.24)&(y<0.16)&(np.abs(x)>0.06)&(np.abs(x)<0.58)
    dark=band&(col.mean(axis=1)<0.30)
    col[dark]=np.array([0.05,0.045,0.045])
    # Chin beard and moustache speckle, subtle.
    hashv=np.sin(x*127.1+y*311.7+z*74.7)*43758.5453; hashv=hashv-np.floor(hashv)
    beard=front&(ellipse(0,-0.76,0.30,0.13)<1)&(hashv>0.78)
    col[beard]=col[beard]*0.84+np.array([0.12,0.09,0.07])*0.16
    return np.clip(col,0,1)

if __name__=='__main__':
    g0=load_clean(); print('clean',len(g0.vertices),len(g0.faces),g0.bounds)
    g=warp(g0); print('warped bounds',g.bounds)
    g=decimate(g,140000); print('decimated',len(g.vertices),len(g.faces),g.bounds,'watertight',g.is_watertight)
    col,w=project_colors(g); col=repaint_colors(g,col)
    print('color mean',col.mean(0),'weight mean',w.mean())
    g.visual.vertex_colors=(np.column_stack([srgb_to_linear(col),np.ones(len(col))])*255).astype(np.uint8)
    os.makedirs(os.path.join(ROOT,'..','..','output'),exist_ok=True)
    g.export(os.path.join(ROOT,'..','..','output','v5-colored-test.glb'))
    np.savez(os.path.join(ROOT,'..','..','output','v5-colored-test.npz'),vertices=g.vertices,faces=g.faces,colors=col)
    print('exported')
