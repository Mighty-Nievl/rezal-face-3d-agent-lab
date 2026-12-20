# Script referensi dari pembangunan v5.1/v6. Jalur file sudah disesuaikan ke repo ini.
# Basis mentah Hunyuan tidak disertakan karena 20 MB, jadi script ini tidak jalan apa adanya.
# Pakai sebagai resep part dan parameter, bukan sebagai perintah siap jalan.
import os,sys,math,json,struct,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, trimesh
from build_v51_base import load_clean,decimate,project_colors,srgb_to_linear,smoothstep,ROOT

ap=argparse.ArgumentParser(); ap.add_argument('--round',type=int,default=1); ap.add_argument('--out',default=''); ap.add_argument('--stats',default='')
args=ap.parse_args(); R=args.round
# round tweaks: 1 first rebuild, 2 bigger eyes/lighter hair, 3 final balance
T={
1:dict(eye=1.00,iris=1.00,brow=1.00,glass=1.00,hair_light=0.00,nose=1.00,lip=1.00),
2:dict(eye=1.08,iris=1.10,brow=1.12,glass=0.97,hair_light=0.10,nose=1.08,lip=1.08),
3:dict(eye=1.05,iris=1.08,brow=1.08,glass=0.98,hair_light=0.07,nose=1.05,lip=1.05),
4:dict(eye=1.05,iris=1.08,brow=1.08,glass=0.98,hair_light=0.03,nose=1.00,lip=1.00),
5:dict(eye=1.05,iris=1.08,brow=1.08,glass=0.98,hair_light=0.03,nose=1.00,lip=1.00),
6:dict(eye=1.05,iris=1.08,brow=1.08,glass=0.98,hair_light=0.03,nose=1.00,lip=1.00),
7:dict(eye=1.05,iris=1.08,brow=1.08,glass=0.98,hair_light=0.03,nose=1.00,lip=1.00),
8:dict(eye=1.05,iris=1.08,brow=1.08,glass=0.98,hair_light=0.03,nose=1.00,lip=1.00),
}[R]

def ellipsoid(center,radii,sections=36,stacks=24):
    g=trimesh.creation.uv_sphere(radius=1.0,count=[sections,stacks])
    g.vertices=g.vertices*np.array(radii)+np.array(center); return g

def chaikin(pts,closed=False,iters=2):
    pts=np.array(pts,dtype=float)
    if closed: pts=np.vstack([pts,pts[0]])
    for _ in range(iters):
        if closed:
            q=[]
            for i in range(len(pts)-1): q.append(.75*pts[i]+.25*pts[i+1]);q.append(.25*pts[i]+.75*pts[i+1])
            pts=np.array(q+[q[0]])
        else:
            q=[pts[0]]
            for i in range(len(pts)-1): q.append(.75*pts[i]+.25*pts[i+1]);q.append(.25*pts[i]+.75*pts[i+1])
            q.append(pts[-1]);pts=np.array(q)
    return pts

def tube(points,radius=.02,segments=16,closed=False,radii=None,ry=None,rz=None):
    pts=chaikin(points,closed,2); n=len(pts)
    def prof(v,default):
        if v is None:return np.full(n,default)
        return np.interp(np.linspace(0,1,n),np.linspace(0,1,len(v)),v)
    radii_y=prof(ry,radius); radii_z=prof(rz,radius)
    if radii is not None: radii_y=prof(radii,radius);radii_z=radii_y.copy()
    verts=[];faces=[];up=np.array([0,0,1.])
    for i,p in enumerate(pts):
        if closed: tangent=pts[(i+1)%(n-1)]-pts[i-1] if i<n-1 else pts[1]-pts[-2]
        else:tangent=pts[min(i+1,n-1)]-pts[max(i-1,0)]
        tangent/=np.linalg.norm(tangent)+1e-9
        normal=np.cross(up,tangent)
        if np.linalg.norm(normal)<1e-5:normal=np.array([1.,0,0])
        normal/=np.linalg.norm(normal); binormal=np.cross(tangent,normal);binormal/=np.linalg.norm(binormal)
        for j in range(segments):
            a=2*math.pi*j/segments
            # normal mostly vertical for front paths, binormal mostly depth
            verts.append(p+math.cos(a)*normal*radii_y[i]+math.sin(a)*binormal*radii_z[i])
    rings=n-1 if closed else n-1
    for i in range(rings):
        i2=(i+1)%n
        for j in range(segments):
            j2=(j+1)%segments
            faces += [[i*segments+j,i2*segments+j,i2*segments+j2],[i*segments+j,i2*segments+j2,i*segments+j2]]
    if not closed:
        c0=len(verts);verts.append(pts[0]);c1=len(verts);verts.append(pts[-1])
        for j in range(segments):
            j2=(j+1)%segments;faces += [[c0,j2,j],[c1,(n-1)*segments+j,(n-1)*segments+j2]]
    return trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True)

def rounded_rect_points(cx,cy,z,w,h,r,seg=10):
    pts=[];corners=[(cx+w/2-r,cy+h/2-r,0),(cx-w/2+r,cy+h/2-r,90),(cx-w/2+r,cy-h/2+r,180),(cx+w/2-r,cy-h/2+r,270)]
    for ccx,ccy,start in corners:
        for i in range(seg+1):
            a=math.radians(start+90*i/seg);x=ccx+r*math.cos(a);y=ccy+r*math.sin(a)
            pts.append([x,y,z-0.045*((x-cx)/(w/2))**2-0.012*((y-cy)/(h/2))**2])
    return pts

def merge(geoms):return trimesh.util.concatenate(geoms)

# ---------- base skull, proportions restored ----------
g0=load_clean();raw_v,raw_f=len(g0.vertices),len(g0.faces)
v=g0.vertices.copy();x,y,z=v[:,0],v[:,1],v[:,2]
# widen hair/cheeks mildly, keep height; lower face slightly longer and fuller
x2=x*(1.045+(0.075 if R>=2 else 0.035)*np.exp(-((y+0.42)/0.36)**2)+0.030*np.exp(-((y+0.72)/0.30)**2)+0.018*np.exp(-((y-0.55)/0.38)**2))
y2=np.where(y<0.45,0.45+(y-0.45)*(0.985 if R>=2 else 1.025),y*1.01)
z2=z*0.97
if R>=4:
    y2=np.where(y2<-0.50,-0.50+(y2+0.50)*0.92,y2)
    x2=x2*(1+0.065*np.exp(-((y+0.72)/0.30)**2)+0.035*np.exp(-((y+0.45)/0.32)**2))
# fuller front cheeks and jaw, smooth
cheek=np.exp(-(((np.abs(x)-0.43)/0.27)**2+((y+0.42)/0.34)**2))*smoothstep(0.0,0.42,z)
z2+=(0.052 if R>=2 else 0.030)*cheek
# nose mass in base too: widen wings, forward tip
nose=np.exp(-((x/0.19)**2+((y+0.38)/0.25)**2))*smoothstep(0.28,0.55,z)
x2+=np.sign(x)*0.045*nose*(np.abs(x)/0.19);z2+=0.028*nose
# flatten eye/brow/glasses fused relief so new parts sit cleanly
for cx in [-0.27,0.27]:
    d=((x-cx)/0.19)**2+((y+0.07)/0.15)**2;a=np.exp(-d*1.7)*smoothstep(0.35,0.58,z)
    z2=z2*(1-0.22*a)+0.585*(0.22*a)
    d=((x-cx)/0.23)**2+((y-0.05)/0.11)**2;a=np.exp(-d*1.8)*smoothstep(0.35,0.58,z)
    z2=z2*(1-0.18*a)+0.60*(0.18*a)
# mouth area soften
d=(x/0.31)**2+((y+0.65)/0.17)**2;a=np.exp(-d*1.6)*smoothstep(0.35,0.58,z);z2=z2*(1-0.16*a)+0.61*(0.16*a)
# chin rounder forward
chin=np.exp(-((x/0.36)**2+((y+0.92)/0.22)**2));x2*=1+0.035*chin;z2+=0.022*chin*smoothstep(-0.1,0.35,z)
g=decimate(trimesh.Trimesh(vertices=np.column_stack([x2,y2,z2]),faces=g0.faces.copy(),process=False),118000)
col,w=project_colors(g)
v=g.vertices;x,y,z=v[:,0],v[:,1],v[:,2];n=g.vertex_normals
# smooth colors
for _ in range(2):
    acc=np.zeros_like(col);cnt=np.zeros(len(col));e=g.edges_unique
    np.add.at(acc,e[:,0],col[e[:,1]]);np.add.at(acc,e[:,1],col[e[:,0]]);np.add.at(cnt,e[:,0],1);np.add.at(cnt,e[:,1],1)
    col=col*0.72+(acc/np.maximum(cnt,1)[:,None])*0.28
# procedural clay skin blended over projection to kill orange blotches/ghosts
skin_base=np.array([0.83,0.56,0.38]);skin_hi=np.array([0.90,0.65,0.46]);skin_sh=np.array([0.68,0.42,0.28])
shade=np.clip(0.45+0.35*n[:,2]+0.20*n[:,1],0,1)
skin_col=skin_sh[None,:]*(1-shade[:,None])+skin_hi[None,:]*shade[:,None]
skin_col=skin_col*0.55+skin_base[None,:]*0.45
# hair zones with broad strand bands following sweep direction
strand=0.5+0.5*np.sin(24*(x*0.72+y*0.95)+10*z+3.5*np.sin(13*x-8*y))
strand=np.clip(strand,0,1)**1.35
if R>=2: strand=0.38+0.34*strand
if R>=4: strand=0.42+0.20*strand
if R>=5: strand=0.46+0.14*strand
hair_dark=np.array([0.105,0.088,0.078]);hair_mid=np.array([0.24,0.20,0.175]);hair_hi=np.array([0.46,0.40,0.34])+T['hair_light']
hair_col=hair_dark[None,:]*(1-strand[:,None])+hair_mid[None,:]*strand[:,None]
hair_col=hair_col*(1-0.42*strand[:,None]**2)+hair_hi[None,:]*(0.42*strand[:,None]**2)
hairline=0.50-0.30*np.clip(np.abs(x)/0.62,0,1)**2
top=smoothstep(hairline-0.035,hairline+0.035,y);back=smoothstep(0.05,-0.28,z)*smoothstep(-0.88,-0.55,y)
side=smoothstep(0.44,0.56,np.abs(x))*smoothstep(-0.34,-0.08,y)*smoothstep(0.54,0.10,z)
hm=np.clip(np.maximum(top,np.maximum(back,side)),0,1)
forehead=(z>0.30)&(y<0.54)&(np.abs(x)<0.48);hm=np.where(forehead,np.minimum(hm,smoothstep(0.46,0.56,y)),hm)
if R>=5:
    hm=np.maximum(hm,smoothstep(hairline-0.02,hairline+0.02,y))
    hm=np.maximum(hm,smoothstep(0.42,0.54,np.abs(x))*smoothstep(-0.36,-0.10,y))
if R>=6:
    hm=np.maximum(hm,smoothstep(0.40,0.47,y)*(z>0.18))
    hm=np.maximum(hm,smoothstep(0.38,0.50,np.abs(x))*smoothstep(-0.38,-0.12,y)*(z>-0.05))
ear=(np.abs(x)>0.66)&(y>-0.42)&(y<0.08)&(z>-0.20)&(z<0.34);hm=np.where(ear,0,hm)
# front skin mostly procedural, retain 28% projection for clay variation
front=smoothstep(0.18,0.48,z)*(1-hm)
proj_keep=0.0 if R>=7 else 0.28
col=col*(proj_keep*front[:,None]+(1-front[:,None]))+skin_col*((1-proj_keep)*front[:,None])
side_skin=(hm<0.35)&(y<0.42)&~ear
col=np.where(side_skin[:,None],skin_col,col)
col=col*(1-hm[:,None])+hair_col*hm[:,None]
col=np.where(ear[:,None],np.array([0.80,0.50,0.34])[None,:],col)
fore_clean=(z>0.32)&(y>0.02)&(y<0.48)&(np.abs(x)<0.46)
col=np.where(fore_clean[:,None],skin_col,col)
# repaint fused feature ghosts at v6 landmark positions
def ellipse(cx,cy,rx,ry):return ((x-cx)/rx)**2+((y-cy)/ry)**2
frontb=z>0.30
for cx in [-0.27,0.27]:
    for cy,rx,ry in [(-0.07,0.20,0.13),(0.05,0.24,0.10)]:
        d=ellipse(cx,cy,rx,ry);m=frontb&(d<1.5);a=(smoothstep(1.35,0.35,d)*0.96)[m]
        col[m]=col[m]*(1-a[:,None])+skin_col[m]*a[:,None]
band=frontb&(y>-0.34)&(y<0.08)&(np.abs(x)>0.03)&(np.abs(x)<0.68)
dark=band&(col.mean(axis=1)<0.45);col[dark]=skin_col[dark]
d=ellipse(0,-0.65,0.34,0.16);m=frontb&(d<1.4);a=(smoothstep(1.25,0.35,d)*0.92)[m]
col[m]=col[m]*(1-a[:,None])+skin_col[m]*a[:,None]
# subtle beard speckle only
hashv=np.sin(x*127.1+y*311.7+z*74.7)*43758.5453;hashv-=np.floor(hashv)
beard=frontb&(ellipse(0,-0.90,0.30,0.15)<1)&(hashv>(0.93 if R>=7 else 0.82))
col[beard]=col[beard]*0.82+np.array([0.14,0.10,0.08])*0.18
col=np.clip(col,0,1)

# morphs at v6 positions
def morph_senyum(v):
    d=np.zeros_like(v);x,y,z=v[:,0],v[:,1],v[:,2]
    for cx in [-0.26,0.26]:
        a=np.exp(-(((x-cx)/0.22)**2+((y+0.65)/0.22)**2)*1.7)*(z>0.25)
        d[:,0]+=np.sign(cx)*0.050*a;d[:,1]+=0.060*a;d[:,2]+=0.014*a
    cheek=np.exp(-(((np.abs(x)-0.43)/0.27)**2+((y+0.48)/0.28)**2))*(z>0.25)
    d[:,1]+=0.030*cheek;d[:,2]+=0.020*cheek;return d
def morph_mulut(v):
    d=np.zeros_like(v);x,y,z=v[:,0],v[:,1],v[:,2]
    a=smoothstep(-0.56,-0.82,y)*(1-smoothstep(0.46,0.72,np.abs(x)));a=np.where(z>-0.25,a,a*0.35)
    d[:,1]-=0.17*a;d[:,2]-=0.038*a
    lip=np.exp(-((x/0.29)**2+((y+0.69)/0.14)**2))*(z>0.3);d[:,1]-=0.060*lip;return d
def morph_kedip(v):
    d=np.zeros_like(v);x,y,z=v[:,0],v[:,1],v[:,2]
    for cx in [-0.27,0.27]:
        a=np.exp(-(((x-cx)/0.18)**2+((y+0.03)/0.12)**2))*(z>0.35);d[:,1]-=0.085*a;d[:,2]+=0.012*a
    return d
morphs={'Senyum':morph_senyum(v),'MulutBuka':morph_mulut(v),'Kedip':morph_kedip(v)}

# ---------- rebuilt identity parts ----------
parts=[]
M={
 'kulit':([0.85,0.58,0.40,1],0.68,0),'kulitHidung':([0.84,0.55,0.37,1],0.62,0),
 'putihMata':([0.97,0.95,0.91,1],0.30,0),'iris':([0.30,0.15,0.07,1],0.24,0),
 'pupil':([0.015,0.012,0.01,1],0.20,0),'highlight':([1,1,1,1],0.12,0),
 'alis':([0.20,0.155,0.13,1],0.72,0),'rambutGelap':([0.16,0.135,0.12,1],0.58,0),
 'rambutTengah':([0.27,0.225,0.20,1],0.55,0),'rambutHighlight':([0.48,0.42,0.36,1],0.50,0),
 'kacamata':([0.24,0.22,0.21,1],0.36,0.02),'lensa':([0.78,0.87,0.92,0.035],0.10,0),
 'bibir':([0.70,0.43,0.36,1],0.52,0),'bibirBawah':([0.74,0.48,0.40,1],0.50,0),
 'rongga':([0.15,0.025,0.025,1],0.65,0),'gigi':([0.97,0.94,0.87,1],0.32,0),
 'lidah':([0.72,0.29,0.31,1],0.48,0),'gelap':([0.08,0.06,0.05,1],0.7,0),
 'janggut':([0.16,0.12,0.10,0.20],0.8,0),
}
def add(name,geom,mat,parent='Kepala',translation=(0,0,0),scale=(1,1,1)):
    parts.append(dict(name=name,geom=geom,mat=mat,parent=parent,translation=translation,scale=scale))
PIVOT=np.array([0,-0.65,0.0])
# Hair locks: broad swept clay ribbons, embedded into skull
hair_dark=[];hair_mid=[];hair_hi=[]
lock_defs=[
 ([(-0.62,0.58,0.30),(-0.34,0.82,0.43),(0.05,0.98,0.40),(0.42,0.96,0.22),(0.62,0.82,0.05)],[0.10,0.145,0.15,0.12,0.055],'mid'),
 ([(-0.68,0.42,0.36),(-0.38,0.66,0.52),(0.02,0.80,0.52),(0.42,0.78,0.34),(0.66,0.62,0.12)],[0.09,0.14,0.145,0.115,0.05],'dark'),
 ([(-0.66,0.28,0.42),(-0.34,0.50,0.58),(0.08,0.62,0.56),(0.46,0.58,0.38),(0.68,0.42,0.16)],[0.075,0.12,0.125,0.10,0.045],'mid'),
 ([(-0.58,0.72,0.18),(-0.22,0.94,0.30),(0.20,1.02,0.24),(0.52,0.92,0.08)],[0.07,0.11,0.10,0.04],'hi'),
 ([(-0.48,0.55,0.50),(-0.12,0.72,0.60),(0.28,0.74,0.48),(0.55,0.62,0.28)],[0.045,0.065,0.06,0.03],'hi'),
 ([(-0.38,0.40,0.58),(0.0,0.54,0.63),(0.36,0.52,0.50)],[0.035,0.05,0.028],'hi'),
 ([(0.58,0.62,0.24),(0.70,0.42,0.28),(0.72,0.16,0.22),(0.68,-0.08,0.12)],[0.10,0.11,0.09,0.045],'dark'),
 ([(0.48,0.72,0.30),(0.64,0.50,0.36),(0.67,0.24,0.30)],[0.07,0.085,0.05],'mid'),
 ([(-0.62,0.50,0.30),(-0.72,0.28,0.30),(-0.72,0.02,0.22),(-0.68,-0.18,0.12)],[0.10,0.105,0.085,0.04],'dark'),
 ([(-0.52,0.62,0.36),(-0.66,0.40,0.40),(-0.68,0.14,0.32)],[0.07,0.08,0.045],'mid'),
 ([(-0.55,0.72,-0.25),(-0.20,0.92,-0.42),(0.25,0.90,-0.42),(0.58,0.68,-0.25)],[0.11,0.14,0.13,0.08],'dark'),
 ([(-0.62,0.42,-0.38),(-0.25,0.62,-0.58),(0.25,0.60,-0.58),(0.62,0.38,-0.38)],[0.10,0.13,0.12,0.08],'mid'),
 ([(-0.58,0.08,-0.48),(-0.20,0.28,-0.68),(0.25,0.26,-0.68),(0.58,0.04,-0.48)],[0.09,0.12,0.11,0.07],'dark'),
 ([(-0.48,-0.28,-0.42),(-0.15,-0.08,-0.62),(0.25,-0.10,-0.60),(0.50,-0.32,-0.40)],[0.07,0.10,0.09,0.05],'mid'),
]

if R>=2:
    # Round 2: diagonal swept locks, thinner and embedded, no horizontal sausage bands.
    lock_defs=[
     ([(-0.66,0.46,0.34),(-0.42,0.70,0.48),(-0.05,0.88,0.46),(0.34,0.94,0.30),(0.58,0.86,0.12)],[0.045,0.085,0.095,0.075,0.025],'mid'),
     ([(-0.68,0.34,0.40),(-0.44,0.56,0.55),(-0.06,0.72,0.55),(0.34,0.76,0.40),(0.62,0.64,0.18)],[0.04,0.08,0.09,0.07,0.022],'dark'),
     ([(-0.64,0.22,0.45),(-0.38,0.42,0.59),(0.02,0.56,0.57),(0.40,0.58,0.42),(0.64,0.46,0.20)],[0.035,0.07,0.08,0.062,0.02],'mid'),
     ([(-0.56,0.62,0.28),(-0.28,0.84,0.40),(0.12,0.98,0.34),(0.46,0.98,0.16)],[0.035,0.07,0.065,0.02],'hi'),
     ([(-0.50,0.48,0.50),(-0.18,0.66,0.60),(0.20,0.74,0.50),(0.50,0.68,0.30)],[0.025,0.045,0.042,0.016],'hi'),
     ([(-0.42,0.34,0.58),(-0.08,0.48,0.63),(0.30,0.52,0.50)],[0.02,0.034,0.014],'hi'),
     ([(0.52,0.72,0.26),(0.66,0.50,0.30),(0.70,0.24,0.25),(0.67,-0.02,0.15)],[0.055,0.07,0.06,0.028],'dark'),
     ([(0.42,0.82,0.28),(0.60,0.60,0.36),(0.65,0.34,0.32)],[0.04,0.055,0.03],'mid'),
     ([(-0.60,0.54,0.30),(-0.70,0.32,0.32),(-0.71,0.06,0.24),(-0.67,-0.16,0.14)],[0.055,0.065,0.055,0.025],'dark'),
     ([(-0.50,0.66,0.36),(-0.63,0.44,0.42),(-0.66,0.18,0.34)],[0.04,0.052,0.028],'mid'),
     ([(-0.52,0.76,-0.22),(-0.18,0.94,-0.40),(0.24,0.92,-0.40),(0.56,0.72,-0.24)],[0.06,0.085,0.08,0.04],'dark'),
     ([(-0.60,0.48,-0.36),(-0.24,0.68,-0.56),(0.24,0.66,-0.56),(0.60,0.44,-0.36)],[0.055,0.08,0.075,0.04],'mid'),
     ([(-0.57,0.16,-0.46),(-0.20,0.36,-0.66),(0.24,0.34,-0.66),(0.57,0.12,-0.46)],[0.05,0.075,0.07,0.035],'dark'),
     ([(-0.48,-0.18,-0.42),(-0.14,0.02,-0.62),(0.24,0.0,-0.60),(0.50,-0.22,-0.40)],[0.04,0.065,0.06,0.03],'mid'),
    ]

if R>=3:
    # Round 3: dense overlapping swept locks over a solid hair shell.
    lock_defs=[]
    rows=[
      (0.78,0.30,'dark'),(0.70,0.42,'mid'),(0.62,0.50,'dark'),(0.54,0.56,'mid'),
      (0.46,0.60,'dark'),(0.38,0.62,'mid'),(0.86,0.18,'mid'),(0.92,0.05,'dark')]
    for i,(yy,zz,kind) in enumerate(rows):
        lock_defs.append(([(-0.68,yy-0.24,zz-0.10),(-0.42,yy-0.06,zz+0.04),(-0.02,yy+0.05,zz+0.05),(0.38,yy+0.03,zz-0.06),(0.64,yy-0.10,zz-0.22)],
                          [0.030,0.072,0.082,0.066,0.020],kind))
    # highlight ribbons following the same sweep
    for yy,zz in [(0.74,0.50),(0.64,0.58),(0.54,0.63),(0.84,0.34)]:
        lock_defs.append(([(-0.52,yy-0.16,zz),(-0.18,yy+0.02,zz+0.05),(0.24,yy+0.04,zz-0.02),(0.52,yy-0.04,zz-0.16)],
                          [0.016,0.034,0.032,0.012],'hi'))
    # sides and back, dense vertical/diagonal locks
    lock_defs += [
     ([(0.54,0.70,0.24),(0.67,0.46,0.30),(0.70,0.18,0.25),(0.67,-0.08,0.15)],[0.055,0.075,0.065,0.030],'dark'),
     ([(0.44,0.78,0.30),(0.60,0.56,0.37),(0.65,0.30,0.33)],[0.042,0.058,0.034],'mid'),
     ([(-0.58,0.56,0.30),(-0.70,0.32,0.33),(-0.71,0.04,0.25),(-0.67,-0.18,0.14)],[0.055,0.070,0.060,0.028],'dark'),
     ([(-0.48,0.68,0.36),(-0.62,0.44,0.42),(-0.66,0.16,0.35)],[0.042,0.056,0.032],'mid'),
     ([(-0.52,0.78,-0.20),(-0.18,0.96,-0.38),(0.24,0.94,-0.38),(0.56,0.74,-0.22)],[0.060,0.088,0.082,0.040],'dark'),
     ([(-0.60,0.50,-0.34),(-0.24,0.70,-0.54),(0.24,0.68,-0.54),(0.60,0.46,-0.34)],[0.055,0.082,0.078,0.040],'mid'),
     ([(-0.57,0.18,-0.44),(-0.20,0.38,-0.64),(0.24,0.36,-0.64),(0.57,0.14,-0.44)],[0.050,0.078,0.074,0.036],'dark'),
     ([(-0.48,-0.16,-0.40),(-0.14,0.04,-0.60),(0.24,0.02,-0.58),(0.50,-0.20,-0.38)],[0.042,0.068,0.064,0.032],'mid'),
    ]

if R>=4:
    # Round 4: base Hunyuan hair geometry carries the locks. Only silhouette tips are added.
    lock_defs=[
     ([(-0.30,0.88,0.30),(0.02,1.02,0.28),(0.34,1.00,0.14),(0.54,0.90,0.02)],[0.055,0.075,0.055,0.016],'mid'),
     ([(-0.58,0.62,0.34),(-0.34,0.82,0.44),(0.02,0.92,0.42)],[0.045,0.065,0.035],'hi'),
     ([(0.50,0.78,0.22),(0.66,0.62,0.20),(0.74,0.42,0.12)],[0.045,0.055,0.018],'dark'),
     ([(-0.62,0.48,0.30),(-0.73,0.30,0.26),(-0.74,0.08,0.18)],[0.045,0.052,0.020],'dark'),
     ([(-0.20,0.72,0.52),(0.16,0.82,0.48),(0.44,0.76,0.32)],[0.020,0.032,0.014],'hi'),
     ([(-0.42,0.52,0.56),(-0.06,0.64,0.58),(0.30,0.62,0.46)],[0.016,0.028,0.012],'hi'),
    ]

if R>=5:
    # Round 5/6: no tube locks. Hunyuan hair geometry plus vertex colour only.
    lock_defs=[]
for pts,radii,kind in lock_defs:
    geom=tube(pts,segments=18,ry=radii,rz=[r*0.58 for r in radii])
    {'dark':hair_dark,'mid':hair_mid,'hi':hair_hi}[kind].append(geom)

if R==7:
    # Gemini Neon round: flattened ellipsoid clumps, not tubes.
    def clump(center,radii,rot_z,rot_y=0):
        g=ellipsoid([0,0,0],radii,36,22)
        cz,sz=math.cos(rot_z),math.sin(rot_z);cy,sy=math.cos(rot_y),math.sin(rot_y)
        Rz=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]);Ry=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
        g.vertices=g.vertices@(Ry@Rz).T+np.array(center);return g
    hair_dark += [
      clump([-0.34,0.72,0.40],[0.34,0.085,0.075],0.42),
      clump([-0.10,0.84,0.36],[0.36,0.090,0.080],0.30),
      clump([0.18,0.90,0.26],[0.32,0.082,0.072],0.16),
      clump([-0.44,0.54,0.48],[0.30,0.075,0.068],0.48),
      clump([-0.16,0.64,0.52],[0.33,0.080,0.072],0.34),
      clump([0.16,0.70,0.44],[0.30,0.075,0.066],0.20),
      clump([0.58,0.48,0.28],[0.10,0.26,0.070],-0.18),
      clump([-0.62,0.40,0.32],[0.10,0.25,0.070],0.16),
      clump([-0.20,0.78,-0.42],[0.34,0.09,0.08],0.25),
      clump([0.20,0.72,-0.48],[0.32,0.085,0.075],-0.12),
      clump([0.0,0.42,-0.62],[0.38,0.10,0.08],0.05),
    ]
    hair_hi += [
      clump([-0.22,0.80,0.48],[0.28,0.035,0.035],0.36),
      clump([0.08,0.92,0.38],[0.26,0.032,0.032],0.20),
      clump([-0.28,0.62,0.58],[0.26,0.030,0.030],0.40),
      clump([0.04,0.72,0.54],[0.25,0.030,0.030],0.24),
    ]
if hair_dark:add('RambutGelap',merge(hair_dark),'rambutGelap',translation=(0,-PIVOT[1],0))
if hair_mid:add('RambutTengah',merge(hair_mid),'rambutTengah',translation=(0,-PIVOT[1],0))
if hair_hi:add('RambutHighlight',merge(hair_hi),'rambutHighlight',translation=(0,-PIVOT[1],0))
# Eyes, brows
for side,cx in [('Kiri',-0.27),('Kanan',0.27)]:
    add(f'BolaMata{side}',ellipsoid([0,0,-0.018],[0.126*T['eye'],0.060*T['eye'],0.038],40,26),'putihMata',parent=f'Mata{side}')
    add(f'Iris{side}',ellipsoid([0,0,0.020],[0.072*T['iris'],0.072*T['iris'],0.020],36,24),'iris',parent=f'Pupil{side}')
    add(f'PupilHitam{side}',ellipsoid([0,0,0.038],[0.033,0.033,0.010],30,20),'pupil',parent=f'Pupil{side}')
    add(f'KilauMata{side}',ellipsoid([-0.020,0.024,0.050],[0.009,0.009,0.004],16,12),'highlight',parent=f'Pupil{side}')
    # upper eyelid line as soft skin arc, plus blink shell
    arc=[[-0.125,0.010,0.030],[-0.07,0.052,0.040],[0,0.064,0.044],[0.07,0.052,0.040],[0.125,0.010,0.030]]
    add(f'GarisKelopak{side}',tube(arc,segments=12,ry=[0.006,0.010,0.011,0.010,0.006],rz=[0.006,0.009,0.010,0.009,0.006]),'kulit',parent=f'Mata{side}')
    add(f'Kelopak{side}',ellipsoid([0,0,0.006],[0.132,0.068,0.042],40,26),'kulit',parent=f'Mata{side}',translation=(0,0.068,0),scale=(1,0.30,1))
    # brow mass: broad, straight, tapered, clay volume
    pts=[[cx-0.185,0.052,0.585],[cx-0.10,0.075,0.645],[cx,0.083,0.665],[cx+0.10,0.073,0.645],[cx+0.185,0.045,0.585]]
    add(f'Alis{side}',tube(pts,segments=18,ry=[0.009,0.027,0.033,0.027,0.008],rz=[0.008,0.020,0.024,0.020,0.007]),'alis',translation=(0,-PIVOT[1],0))
    # scale brow thickness by rebuilding scale y around its center is approximated by node scale; keep 1 to avoid position shift
# Glasses: wider, shorter, rounder, thinner
frame=[]
for cx in [-0.335,0.335]:
    frame.append(tube(rounded_rect_points(cx,-0.15,0.700,0.52*T['glass'],0.305,0.145),radius=0.0085,segments=14,closed=True))
frame.append(tube([[-0.078,-0.035,0.705],[0,-0.018,0.725],[0.078,-0.035,0.705]],radius=0.009,segments=12))
for sgn in [-1,1]:
    frame.append(tube([[sgn*0.575,-0.035,0.665],[sgn*0.70,-0.045,0.42],[sgn*0.775,-0.070,0.16],[sgn*0.775,-0.16,0.03]],radius=0.0085,segments=12))
add('Kacamata',merge(frame),'kacamata',translation=(0,-PIVOT[1],0))
lens=[ellipsoid([cx,-0.15,0.692],[0.235,0.145,0.003],44,26) for cx in [-0.335,0.335]]
add('LensaKacamata',merge(lens),'lensa',translation=(0,-PIVOT[1],0))
# Nose rebuilt as clay masses
nose_parts=[ellipsoid([0,-0.20,0.625],[0.085*T['nose'],0.19,0.065],36,24),ellipsoid([0,-0.385,0.655],[0.112*T['nose'],0.082,0.062],40,26)]
for sgn in [-1,1]:nose_parts.append(ellipsoid([sgn*0.118*T['nose'],-0.425,0.625],[0.076,0.062,0.050],32,22))
add('Hidung',merge(nose_parts),'kulitHidung',translation=(0,-PIVOT[1],0))
nostrils=[ellipsoid([sgn*0.056,-0.462,0.685],[0.020,0.009,0.006],20,14) for sgn in [-1,1]]
add('LubangHidung',merge(nostrils),'gelap',translation=(0,-PIVOT[1],0))
# Mouth interior and lips
add('RonggaMulut',ellipsoid([0,0,0],[0.205,0.105,0.038],40,26),'rongga',parent='MulutDalam')
add('GigiAtas',ellipsoid([0,0.052,0.030],[0.170,0.040,0.020],36,20),'gigi',parent='MulutDalam')
add('Lidah',ellipsoid([0,-0.052,0.028],[0.135,0.040,0.022],36,20),'lidah',parent='MulutDalam')
upper=[[-0.235,-0.632,0.585],[-0.13,-0.620,0.645],[-0.045,-0.630,0.670],[0,-0.642,0.675],[0.045,-0.630,0.670],[0.13,-0.620,0.645],[0.235,-0.632,0.585]]
add('BibirAtas',tube(upper,segments=18,ry=[0.007,0.022,0.029,0.026,0.029,0.022,0.007],rz=[0.007,0.020,0.026,0.024,0.026,0.020,0.007]),'bibir',translation=(0,-PIVOT[1],0))
add('BibirBawah',ellipsoid([0,0,0],[0.180*T['lip'],0.043,0.028],40,24),'bibirBawah',parent='Rahang',translation=(0,-0.245,0.625))
line=[[-0.23,-0.655,0.605],[-0.11,-0.662,0.660],[0,-0.666,0.678],[0.11,-0.662,0.660],[0.23,-0.655,0.605]]
add('GarisMulut',tube(line,segments=12,ry=[0.004,0.007,0.008,0.007,0.004],rz=[0.004,0.006,0.007,0.006,0.004]),'gelap',translation=(0,-PIVOT[1],0))
for sgn in [-1,1]:
    pts=[[sgn*0.025,-0.575,0.675],[sgn*0.12,-0.565,0.665],[sgn*0.22,-0.585,0.615]]
    add('KumisKiri' if sgn<0 else 'KumisKanan',tube(pts,segments=12,ry=[0.006,0.010,0.004],rz=[0.005,0.007,0.003]),'alis',translation=(0,-PIVOT[1],0))

# ---------- GLB writer ----------
meshes=[];materials=[];mat_index={}
materials.append({'name':'KulitRambutVertexColor','pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'roughnessFactor':0.66,'metallicFactor':0},'doubleSided':False});head_mat=0
def get_mat(name):
    if name in mat_index:return mat_index[name]
    color,rough,metal=M[name];lin=srgb_to_linear(np.array(color[:3]))
    m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[float(lin[0]),float(lin[1]),float(lin[2]),color[3]],'roughnessFactor':rough,'metallicFactor':metal},'doubleSided':True}
    if color[3]<1:m['alphaMode']='BLEND'
    materials.append(m);mat_index[name]=len(materials)-1;return mat_index[name]
for k in M:get_mat(k)
buffer=bytearray();buffer_views=[];accessors=[]
def add_accessor(arr,comp_type,typ,normalized=False):
    arr=np.ascontiguousarray(arr);offset=len(buffer);data=arr.tobytes();buffer.extend(data)
    while len(buffer)%4:buffer.append(0)
    buffer_views.append({'buffer':0,'byteOffset':offset,'byteLength':len(data)})
    acc={'bufferView':len(buffer_views)-1,'componentType':comp_type,'count':len(arr),'type':typ}
    if normalized:acc['normalized']=True
    if typ=='VEC3' and comp_type==5126:acc['min']=arr.min(axis=0).astype(float).tolist();acc['max']=arr.max(axis=0).astype(float).tolist()
    accessors.append(acc);return len(accessors)-1
def mesh_entry(name,geom,mat,colors=None,morph_dict=None):
    pos=geom.vertices.astype(np.float32);norm=geom.vertex_normals.astype(np.float32);idx=geom.faces.astype(np.uint32).reshape(-1)
    attrs={'POSITION':add_accessor(pos,5126,'VEC3'),'NORMAL':add_accessor(norm,5126,'VEC3')}
    if colors is not None:
        rgba=(np.column_stack([srgb_to_linear(colors),np.ones(len(colors))])*255).round().astype(np.uint8)
        attrs['COLOR_0']=add_accessor(rgba,5121,'VEC4',normalized=True)
    prim={'attributes':attrs,'indices':add_accessor(idx,5125,'SCALAR'),'material':mat,'mode':4}
    entry={'name':name,'primitives':[prim]}
    if morph_dict:
        prim['targets']=[{'POSITION':add_accessor(delta.astype(np.float32),5126,'VEC3')} for delta in morph_dict.values()]
        entry['extras']={'targetNames':list(morph_dict.keys())};entry['weights']=[0.0]*len(morph_dict)
    meshes.append(entry);return len(meshes)-1
head_mesh=mesh_entry('KepalaMesh',g,head_mat,colors=col,morph_dict=morphs)
part_mesh={p['name']:mesh_entry(p['name'],p['geom'],get_mat(p['mat'])) for p in parts}
nodes=[];node_index={}
def add_node(name,parent=None,translation=None,scale=None,mesh=None):
    node={'name':name}
    if translation is not None:node['translation']=[float(v) for v in translation]
    if scale is not None:node['scale']=[float(v) for v in scale]
    if mesh is not None:node['mesh']=mesh
    nodes.append(node);node_index[name]=len(nodes)-1
    if parent:nodes[node_index[parent]].setdefault('children',[]).append(node_index[name])
    return node_index[name]
add_node('Kepala',translation=PIVOT)
add_node('KepalaMeshNode',parent='Kepala',translation=-PIVOT,mesh=head_mesh)
add_node('Rahang',parent='Kepala',translation=(0,-0.48-PIVOT[1],0.02))
for side,cx in [('Kiri',-0.27),('Kanan',0.27)]:
    add_node(f'Mata{side}',parent='Kepala',translation=(cx,-0.07-PIVOT[1],0.640))
    add_node(f'Pupil{side}',parent=f'Mata{side}',translation=(0,0,0))
add_node('MulutDalam',parent='Rahang',translation=(0,-0.65-(-0.48),0.635),scale=(1,0.08,1))
for p in parts:add_node(p['name'],parent=p['parent'],translation=p['translation'],scale=p['scale'],mesh=part_mesh[p['name']])
out=args.out or os.path.join(ROOT,'..','..','output',f'wajah-rezal-v6-round{R}.glb')
gltf={'asset':{'version':'2.0','generator':f'Muse v6 round {R} total identity rebuild'},'scene':0,'scenes':[{'name':'WajahRezalV6','nodes':[node_index['Kepala']]}],'nodes':nodes,'meshes':meshes,'materials':materials,'accessors':accessors,'bufferViews':buffer_views,'buffers':[{'byteLength':len(buffer)}],'extras':{'basis':'Hunyuan3D-2mv skull only, identity parts rebuilt','morphs':list(morphs.keys()),'round':R}}
json_bytes=json.dumps(gltf,separators=(',',':')).encode()
while len(json_bytes)%4:json_bytes+=b' '
bin_bytes=bytes(buffer)
while len(bin_bytes)%4:bin_bytes+=b'\x00'
os.makedirs(os.path.dirname(out),exist_ok=True)
with open(out,'wb') as f:
    f.write(struct.pack('<III',0x46546C67,2,12+8+len(json_bytes)+8+len(bin_bytes)))
    f.write(struct.pack('<II',len(json_bytes),0x4E4F534A));f.write(json_bytes)
    f.write(struct.pack('<II',len(bin_bytes),0x004E4942));f.write(bin_bytes)
stats={'round':R,'raw_vertices':int(raw_v),'raw_faces':int(raw_f),'head_vertices':int(len(g.vertices)),'head_faces':int(len(g.faces)),'bounds':g.bounds.tolist(),'file':out,'bytes':os.path.getsize(out),'nodes':[n['name'] for n in nodes],'morphs':list(morphs.keys()),'parts':[p['name'] for p in parts],'tweaks':T}
print(json.dumps(stats,indent=2))
if args.stats:
    with open(args.stats,'w') as f:json.dump(stats,f,indent=2)
