import json,sys,os,pickle,math,time,numpy as np,trimesh,manifold3d as m3
from shapely.geometry import Polygon,MultiPolygon,LineString,Point,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
M=m3.Manifold; CS=m3.CrossSection
NAME=sys.argv[1]
HERE=os.path.dirname(os.path.abspath(__file__))
CFG=json.load(open(os.path.join(HERE,f'cfg_{NAME}.json')))
W=os.path.join(os.environ.get('GWORK','/tmp/g'),NAME)+os.sep; os.makedirs(W,exist_ok=True)
OUT=CFG.get('out',f'/mnt/project-files/model-1-75/molds/{NAME}/'); os.makedirs(OUT,exist_ok=True)
if not OUT.endswith(os.sep) and not OUT.endswith('/'): OUT+=os.sep
K=1000/75; FOOT=float(CFG.get('foot',3.0)); ZR=-FOOT; dz=0.2
def cs(g):
    if g is None or g.is_empty: return None
    C=[]
    for p in getattr(g,'geoms',[g]):
        if p.geom_type!='Polygon' or p.area<0.01: continue
        p=orient(p,1.0); C.append([list(map(list,p.exterior.coords[:-1]))]+[list(map(list,h.coords[:-1])) for h in p.interiors])
    if not C: return None
    return CS([c for cc in C for c in cc],m3.FillRule.EvenOdd)
def poly(P):
    P=[[float(a),float(b)] for a,b in P]
    ar=sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))
    if ar<0: P=P[::-1]
    return CS([P])
def prism(g,za,zb):
    c=cs(g); return M.extrude(c,zb-za).translate([0,0,za]) if c else M()
def sv(o,n):
    m=o.to_mesh(); np.savez(W+n+'.npz',v=m.vert_properties[:,:3],f=m.tri_verts)
def L(n):
    z=np.load(W+n+'.npz'); return M(m3.Mesh(vert_properties=z['v'].astype(np.float32),tri_verts=z['f'].astype(np.uint32)))
def tm(o):
    m=o.to_mesh(); return trimesh.Trimesh(m.vert_properties[:,:3],m.tri_verts,process=False)
def halfplane():
    c=CFG.get('cut')
    if not c: return None
    v=(c['x']-CFG['CX'])*K
    return box(-1e4,-1e4,v,1e4) if c['keep']=='lt' else box(v,-1e4,1e4,1e4)
HP=halfplane()
def clipg(g):
    if HP is None or g is None: return g
    return g.intersection(HP).buffer(0)
def loadS():
    return pickle.load(open(W+'slices.pkl','rb'))
def stack(S,key=None,z0=None,z1=None,fn=None,extra=()):
    Ls=[]
    for s in S:
        zb=s['z']-dz/2
        if z0 is not None and zb<z0-1e-6: continue
        if z1 is not None and zb>=z1-1e-6: continue
        g=fn(s) if fn else s[key]
        c=cs(g)
        if c is None: continue
        Ls.append(M.extrude(c,dz+0.002).translate([0,0,zb]))
    Ls+=[e for e in extra if not e.is_empty()]
    return M.batch_boolean(Ls,m3.OpType.Add)
def biggest(o):
    p=sorted(o.decompose(),key=lambda q:-q.volume()); return p[0],[round(q.volume(),2) for q in p[:4]]
