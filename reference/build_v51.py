# Script referensi dari pembangunan v5.1/v6. Jalur file sudah disesuaikan ke repo ini.
# Basis mentah Hunyuan tidak disertakan karena 20 MB, jadi script ini tidak jalan apa adanya.
# Pakai sebagai resep part dan parameter, bukan sebagai perintah siap jalan.
import os,sys,math,json,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, trimesh
from build_v51_base import load_clean,warp,decimate,project_colors,repaint_colors,srgb_to_linear,smoothstep,ROOT

# ---------- geometry helpers ----------
def ellipsoid(center,radii,sections=32,stacks=20):
    g=trimesh.creation.uv_sphere(radius=1.0,count=[sections,stacks])
    g.vertices=g.vertices*np.array(radii)+np.array(center)
    return g

def tube(points,radius=0.02,segments=12,closed=False,radii=None,flatten_z=1.0):
    pts=np.array(points,dtype=float)
    if closed: pts=np.vstack([pts,pts[0]])
    # resample smooth-ish by Chaikin for open/closed paths
    for _ in range(2):
        if closed:
            q=[]
            for i in range(len(pts)-1):
                q.append(0.75*pts[i]+0.25*pts[i+1]); q.append(0.25*pts[i]+0.75*pts[i+1])
            pts=np.array(q+[q[0]])
        else:
            q=[pts[0]]
            for i in range(len(pts)-1):
                q.append(0.75*pts[i]+0.25*pts[i+1]); q.append(0.25*pts[i]+0.75*pts[i+1])
            q.append(pts[-1]); pts=np.array(q)
    n=len(pts)
    if radii is None: radii=np.full(n,radius)
    else: radii=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(radii)),radii)
    verts=[]; faces=[]
    up=np.array([0,0,1.0])
    for i,p in enumerate(pts):
        if closed:
            tangent=pts[(i+1)%(n-1)]-pts[i-1] if i<n-1 else pts[1]-pts[-2]
        else:
            tangent=pts[min(i+1,n-1)]-pts[max(i-1,0)]
        tangent=tangent/(np.linalg.norm(tangent)+1e-9)
        normal=np.cross(up,tangent)
        if np.linalg.norm(normal)<1e-5: normal=np.array([1,0,0.])
        normal/=np.linalg.norm(normal)
        binormal=np.cross(tangent,normal); binormal/=np.linalg.norm(binormal)
        for j in range(segments):
            a=2*math.pi*j/segments
            off=(math.cos(a)*normal+math.sin(a)*binormal)*radii[i]
            off[2]*=flatten_z
            verts.append(p+off)
    rings=n-1 if closed else n
    for i in range(rings if closed else n-1):
        i2=(i+1)%n
        for j in range(segments):
            j2=(j+1)%segments
            faces.append([i*segments+j,i2*segments+j,i2*segments+j2])
            faces.append([i*segments+j,i2*segments+j2,i*segments+j2])
    # caps for open tubes
    if not closed:
        c0=len(verts); verts.append(pts[0]); c1=len(verts); verts.append(pts[-1])
        for j in range(segments):
            j2=(j+1)%segments
            faces.append([c0,j2,j]); faces.append([c1,(n-1)*segments+j,(n-1)*segments+j2])
    return trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True)

def rounded_rect_points(cx,cy,z,w,h,r,seg=8):
    pts=[]
    corners=[(cx+w/2-r,cy+h/2-r,0),(cx-w/2+r,cy+h/2-r,90),(cx-w/2+r,cy-h/2+r,180),(cx+w/2-r,cy-h/2+r,270)]
    for ccx,ccy,start in corners:
        for i in range(seg+1):
            a=math.radians(start+90*i/seg)
            x=ccx+r*math.cos(a); y=ccy+r*math.sin(a)
            zz=z-0.035*((x-cx)/(w/2))**2
            pts.append([x,y,zz])
    return pts

def merge(geoms):
    return trimesh.util.concatenate(geoms)

# ---------- head ----------
g0=load_clean(); raw_v,raw_f=len(g0.vertices),len(g0.faces)
g=decimate(warp(g0),125000)
col,w=project_colors(g); col=repaint_colors(g,col)
# Smooth vertex colours over mesh adjacency to erase projection blotches.
for _ in range(3):
    acc=np.zeros_like(col); cnt=np.zeros(len(col))
    e=g.edges_unique
    np.add.at(acc,e[:,0],col[e[:,1]]); np.add.at(acc,e[:,1],col[e[:,0]])
    np.add.at(cnt,e[:,0],1); np.add.at(cnt,e[:,1],1)
    avg=acc/np.maximum(cnt,1)[:,None]
    col=col*0.68+avg*0.32
v=g.vertices; x,y,z=v[:,0],v[:,1],v[:,2]
# Re-assert clean zones after smoothing: rich hair, smooth side skin, no back band.
strand=0.5+0.5*np.sin(46*x+30*y+22*z+4*np.sin(16*y+10*x))
hair_col=np.array([0.085,0.068,0.058])[None,:]*(0.74+0.26*strand[:,None])+np.array([0.34,0.29,0.24])[None,:]*(0.26*strand[:,None])
top=smoothstep(0.35,0.44,y); back=smoothstep(0.08,-0.24,z)*smoothstep(-0.84,-0.58,y)
side=smoothstep(0.40,0.52,np.abs(x))*smoothstep(-0.22,0.02,y)*smoothstep(0.54,0.16,z)
hm=np.clip(np.maximum(top,np.maximum(back,side)),0,1)
forehead=(z>0.38)&(y<0.42)&(np.abs(x)<0.46); hm=np.where(forehead,np.minimum(hm,smoothstep(0.38,0.46,y)),hm)
ear=(np.abs(x)>0.64)&(y>-0.42)&(y<0.05)&(z>-0.18)&(z<0.34); hm=np.where(ear,0,hm)
col=col*(1-hm[:,None])+hair_col*hm[:,None]
side_skin=(hm<0.35)&((np.abs(x)>0.55)|(z<0.10))&(y<0.34)&~ear
col=np.where(side_skin[:,None],np.array([0.79,0.52,0.35])[None,:],col)
col=np.where(ear[:,None],np.array([0.78,0.48,0.32])[None,:],col)
# Remove fused glasses paint; separate thinner frame replaces it.
band=(z>0.32)&(y>-0.24)&(y<0.17)&(np.abs(x)>0.04)&(np.abs(x)<0.64)
eye_zone=np.zeros(len(v),bool)
for cx in [-0.27,0.27]: eye_zone |= ((x-cx)/0.15)**2+((y-0.01)/0.10)**2<1
dark=band&~eye_zone&(col.mean(axis=1)<0.42)
col[dark]=col[dark]*0.10+np.array([0.82,0.55,0.37])*0.90
for cx in [-0.44,0.44]:
    d=((x-cx)/0.25)**2+((y+0.32)/0.28)**2; m=(z>0.25)&(d<1.5); a=(smoothstep(1.35,0.4,d)*0.50)[m]
    col[m]=col[m]*(1-a[:,None])+np.array([0.82,0.55,0.37])[None,:]*a[:,None]

chin=(z>0.20)&(((x)/0.34)**2+((y+0.76)/0.16)**2<1)
col[chin]=col[chin]*0.35+np.array([0.78,0.50,0.34])*0.65

# morphs
def morph_senyum(v):
    d=np.zeros_like(v); x,y,z=v[:,0],v[:,1],v[:,2]
    for cx in [-0.24,0.24]:
        dist=((x-cx)/0.20)**2+((y+0.52)/0.20)**2
        a=np.exp(-dist*1.8)*(z>0.25)
        d[:,0]+=np.sign(cx)*0.045*a; d[:,1]+=0.055*a; d[:,2]+=0.012*a
    cheek=np.exp(-(((np.abs(x)-0.40)/0.25)**2+((y+0.36)/0.25)**2))*(z>0.25)
    d[:,1]+=0.025*cheek; d[:,2]+=0.018*cheek
    return d
def morph_mulut(v):
    d=np.zeros_like(v); x,y,z=v[:,0],v[:,1],v[:,2]
    # lower face rotates/opens downward, strongest at chin/lower lip, fading at cheeks/ears
    a=smoothstep(-0.44,-0.68,y)*(1-smoothstep(0.42,0.68,np.abs(x)))
    a=np.where(z>-0.25,a,a*0.35)
    d[:,1]-=0.16*a; d[:,2]-=0.035*a
    lip=np.exp(-((x/0.26)**2+((y+0.56)/0.13)**2))*(z>0.3)
    d[:,1]-=0.055*lip
    return d
def morph_kedip(v):
    d=np.zeros_like(v); x,y,z=v[:,0],v[:,1],v[:,2]
    for cx in [-0.27,0.27]:
        a=np.exp(-(((x-cx)/0.16)**2+((y-0.04)/0.11)**2))*(z>0.35)
        d[:,1]-=0.075*a; d[:,2]+=0.010*a
    return d
morphs={'Senyum':morph_senyum(v),'MulutBuka':morph_mulut(v),'Kedip':morph_kedip(v)}

# ---------- parts ----------
parts=[] # dict name, geom, material, parent, translation, scale
M={
 'kulit':([0.84,0.57,0.39,1],0.72,0),
 'putihMata':([0.96,0.94,0.90,1],0.35,0),
 'iris':([0.23,0.11,0.05,1],0.28,0),
 'pupil':([0.015,0.012,0.01,1],0.22,0),
 'highlight':([1,1,1,1],0.15,0),
 'rambut':([0.29,0.22,0.18,1],0.62,0),
 'kacamata':([0.20,0.18,0.17,1],0.38,0.02),
 'lensa':([0.75,0.85,0.90,0.04],0.12,0),
 'bibir':([0.70,0.40,0.33,1],0.54,0),
 'rongga':([0.16,0.025,0.025,1],0.65,0),
 'gigi':([0.96,0.93,0.86,1],0.35,0),
 'lidah':([0.72,0.28,0.30,1],0.5,0),
}
def add(name,geom,mat,parent='Kepala',translation=(0,0,0),scale=(1,1,1)):
    parts.append(dict(name=name,geom=geom,mat=mat,parent=parent,translation=translation,scale=scale))

PIVOT=np.array([0,-0.58,0])
# eyes and lids; local geometry around origin, node translation absolute minus pivot
for side,cx in [('Kiri',-0.27),('Kanan',0.27)]:
    add(f'BolaMata{side}',ellipsoid([0,0,-0.024],[0.092,0.052,0.034],36,24),'putihMata',parent=f'Mata{side}')
    pupil=merge([
        ellipsoid([0,0,0.012],[0.046,0.046,0.013],32,20),
    ])
    # pupil group contains iris mesh and pupil/highlight as separate child meshes via parent name
    add(f'Iris{side}',pupil,'iris',parent=f'Pupil{side}')
    add(f'PupilHitam{side}',ellipsoid([0,0,0.026],[0.021,0.021,0.008],28,18),'pupil',parent=f'Pupil{side}')
    add(f'KilauMata{side}',ellipsoid([-0.013,0.015,0.035],[0.005,0.005,0.003],16,12),'highlight',parent=f'Pupil{side}')
    add(f'Kelopak{side}',ellipsoid([0,0,-0.010],[0.096,0.058,0.028],36,24),'kulit',parent=f'Mata{side}',translation=(0,0.064,0),scale=(1,0.16,1))
    # brow
    sgn=-1 if cx<0 else 1
    pts=[[cx-0.18,-0.018,0.555],[cx-0.09,0.002,0.595],[cx,0.008,0.610],[cx+0.09,0.002,0.595],[cx+0.18,-0.020,0.555]]
    # points are relative to brow center y=0.175 in add translation below
    add(f'Alis{side}',tube(pts,radii=[0.006,0.016,0.020,0.016,0.006],segments=16,flatten_z=0.55),'rambut',parent='Kepala',translation=(0,0.128-PIVOT[1],0))
# glasses
frame_geoms=[]
for cx in [-0.305,0.305]:
    frame_geoms.append(tube(rounded_rect_points(cx,-0.055,0.635,0.46,0.34,0.13),radius=0.010,segments=14,closed=True))
frame_geoms.append(tube([[-0.082,0.072,0.640],[0,0.088,0.658],[0.082,0.072,0.640]],radius=0.011,segments=12))
for sgn in [-1,1]:
    frame_geoms.append(tube([[sgn*0.51,0.055,0.610],[sgn*0.65,0.025,0.40],[sgn*0.73,-0.01,0.14],[sgn*0.74,-0.09,0.02]],radius=0.010,segments=12))
add('Kacamata',merge(frame_geoms),'kacamata',parent='Kepala',translation=(0,-PIVOT[1],0))
lens_geoms=[]
for cx in [-0.305,0.305]:
    # flat rounded lens from scaled cylinder-ish ellipsoid very thin
    lens_geoms.append(ellipsoid([cx,-0.055,0.628],[0.195,0.140,0.003],40,24))
add('LensaKacamata',merge(lens_geoms),'lensa',parent='Kepala',translation=(0,-PIVOT[1],0))
# mouth group under Rahang; geometry local around mouth center
add('RonggaMulut',ellipsoid([0,0,0],[0.190,0.095,0.036],36,24),'rongga',parent='MulutDalam')
add('GigiAtas',ellipsoid([0,0.048,0.028],[0.155,0.036,0.019],32,18),'gigi',parent='MulutDalam')
add('Lidah',ellipsoid([0,-0.048,0.026],[0.125,0.036,0.021],32,18),'lidah',parent='MulutDalam')
# lips and moustache in head space
lip_pts=[[-0.23,-0.505,0.545],[-0.12,-0.522,0.600],[0,-0.530,0.618],[0.12,-0.522,0.600],[0.23,-0.505,0.545]]
add('BibirAtas',tube(lip_pts,radii=[0.006,0.015,0.018,0.015,0.006],segments=16,flatten_z=0.62),'bibir',parent='Kepala',translation=(0,-PIVOT[1],0))
add('BibirBawah',ellipsoid([0,0,0],[0.150,0.034,0.024],36,20),'bibir',parent='Rahang',translation=(0,-0.165,0.585))
for sgn in [-1,1]:
    pts=[[sgn*0.02,-0.462,0.625],[sgn*0.11,-0.452,0.615],[sgn*0.21,-0.468,0.570]]
    add('KumisKiri' if sgn<0 else 'KumisKanan',tube(pts,radii=[0.004,0.007,0.003],segments=10,flatten_z=0.50),'rambut',parent='Kepala',translation=(0,-PIVOT[1],0))

# ---------- GLB writer ----------
meshes=[]; materials=[]; mat_index={}
def get_mat(name):
    if name in mat_index: return mat_index[name]
    color,rough,metal=M[name]
    lin=srgb_to_linear(np.array(color[:3]))
    m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[float(lin[0]),float(lin[1]),float(lin[2]),color[3]],'roughnessFactor':rough,'metallicFactor':metal},'doubleSided':True}
    if color[3]<1: m['alphaMode']='BLEND'
    materials.append(m); mat_index[name]=len(materials)-1; return mat_index[name]
# head material vertex colors
materials.append({'name':'KulitRambutVertexColor','pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'roughnessFactor':0.70,'metallicFactor':0},'doubleSided':False})
head_mat=0
for k in M: get_mat(k)

buffer=bytearray(); buffer_views=[]; accessors=[]
def add_accessor(arr,comp_type,typ,normalized=False):
    arr=np.ascontiguousarray(arr)
    offset=len(buffer); data=arr.tobytes(); buffer.extend(data)
    while len(buffer)%4: buffer.append(0)
    buffer_views.append({'buffer':0,'byteOffset':offset,'byteLength':len(data)})
    acc={'bufferView':len(buffer_views)-1,'componentType':comp_type,'count':len(arr),'type':typ}
    if normalized: acc['normalized']=True
    if typ=='VEC3' and comp_type==5126:
        acc['min']=arr.min(axis=0).astype(float).tolist(); acc['max']=arr.max(axis=0).astype(float).tolist()
    accessors.append(acc); return len(accessors)-1

def mesh_entry(name,geom,mat,colors=None,morph_dict=None):
    pos=geom.vertices.astype(np.float32); norm=geom.vertex_normals.astype(np.float32); idx=geom.faces.astype(np.uint32).reshape(-1)
    attrs={'POSITION':add_accessor(pos,5126,'VEC3'),'NORMAL':add_accessor(norm,5126,'VEC3')}
    if colors is not None:
        rgba=(np.column_stack([srgb_to_linear(colors),np.ones(len(colors))])*255).round().astype(np.uint8)
        attrs['COLOR_0']=add_accessor(rgba,5121,'VEC4',normalized=True)
    prim={'attributes':attrs,'indices':add_accessor(idx,5125,'SCALAR'),'material':mat,'mode':4}
    entry={'name':name,'primitives':[prim]}
    if morph_dict:
        targets=[]
        for mn,delta in morph_dict.items():
            targets.append({'POSITION':add_accessor(delta.astype(np.float32),5126,'VEC3')})
        prim['targets']=targets
        entry['extras']={'targetNames':list(morph_dict.keys())}
        entry['weights']=[0.0]*len(morph_dict)
    meshes.append(entry); return len(meshes)-1

head_mesh=mesh_entry('KepalaMesh',g,head_mat,colors=col,morph_dict=morphs)
part_mesh={}
for p in parts:
    part_mesh[p['name']]=mesh_entry(p['name'],p['geom'],get_mat(p['mat']))

nodes=[]; node_index={}
def add_node(name,parent=None,translation=None,scale=None,mesh=None):
    node={'name':name}
    if translation is not None: node['translation']=[float(x) for x in translation]
    if scale is not None: node['scale']=[float(x) for x in scale]
    if mesh is not None: node['mesh']=mesh
    nodes.append(node); node_index[name]=len(nodes)-1
    if parent:
        nodes[node_index[parent]].setdefault('children',[]).append(node_index[name])
    return node_index[name]

add_node('Kepala',translation=PIVOT)
add_node('KepalaMeshNode',parent='Kepala',translation=-PIVOT,mesh=head_mesh)
add_node('Rahang',parent='Kepala',translation=(0,-0.40-PIVOT[1],0.02))
for side,cx in [('Kiri',-0.27),('Kanan',0.27)]:
    add_node(f'Mata{side}',parent='Kepala',translation=(cx,-0.005-PIVOT[1],0.588))
    add_node(f'Pupil{side}',parent=f'Mata{side}',translation=(0,0,0))
add_node('MulutDalam',parent='Rahang',translation=(0,-0.525-(-0.40),0.590),scale=(1,0.08,1))
for p in parts:
    parent=p['parent']
    # BibirBawah geometry already absolute y/z; its translation compensates Rahang y only
    add_node(p['name'],parent=parent,translation=p['translation'],scale=p['scale'],mesh=part_mesh[p['name']])

gltf={
 'asset':{'version':'2.0','generator':'Muse v5.1 Hunyuan2mv cleanup'},
 'scene':0,'scenes':[{'name':'WajahRezalV51','nodes':[node_index['Kepala']]}],
 'nodes':nodes,'meshes':meshes,'materials':materials,'accessors':accessors,'bufferViews':buffer_views,
 'buffers':[{'byteLength':len(buffer)}],
 'extras':{'basis':'Hunyuan3D-2mv depan kiri kanan','morphs':list(morphs.keys()),'catatan':'Node hierarchy rig, bukan skin armature'}
}
json_bytes=json.dumps(gltf,separators=(',',':')).encode()
while len(json_bytes)%4: json_bytes+=b' '
bin_bytes=bytes(buffer)
while len(bin_bytes)%4: bin_bytes+=b'\x00'
out=os.path.join(ROOT,'..','..','output','wajah-rezal-v5-1.glb')
os.makedirs(os.path.dirname(out),exist_ok=True)
with open(out,'wb') as f:
    f.write(struct.pack('<III',0x46546C67,2,12+8+len(json_bytes)+8+len(bin_bytes)))
    f.write(struct.pack('<II',len(json_bytes),0x4E4F534A)); f.write(json_bytes)
    f.write(struct.pack('<II',len(bin_bytes),0x004E4942)); f.write(bin_bytes)
stats={'raw_vertices':int(raw_v),'raw_faces':int(raw_f),'head_vertices':int(len(g.vertices)),'head_faces':int(len(g.faces)),'bounds':g.bounds.tolist(),'file':out,'bytes':os.path.getsize(out),'nodes':[n['name'] for n in nodes],'morphs':list(morphs.keys()),'parts':[p['name'] for p in parts]}
print(json.dumps(stats,indent=2))
with open(os.path.join(ROOT,'..','..','output','statistik-v5-1.json'),'w') as f: json.dump(stats,f,indent=2)
