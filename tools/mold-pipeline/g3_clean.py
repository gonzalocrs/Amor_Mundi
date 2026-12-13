from g_common import *
t0=time.time()
D=loadS(); S=D['S']; ZT=D['ZT']; CB=D['CB']
out=pickle.load(open(W+'layers.pkl','rb'))
CX,CY,ZRm=CFG['CX'],CFG['CY'],CFG['ZR']
if CFG.get('auto'): CFG.update(json.load(open(W+'cfg_resolved.json')))
# ---- clean courses
def smooth(p,r=1.0):
    q=p.buffer(r,quad_segs=32).buffer(-r,quad_segs=32)
    q=q.buffer(-r,quad_segs=32).buffer(r,quad_segs=32)
    q=max(getattr(q,'geoms',[q]),key=lambda g:g.area)
    return clipg(Polygon(q.exterior).simplify(0.005))
G=[]
for k in range(len(CB)-1):
    g=[i for i,s_ in enumerate(S) if CB[k]<=s_['z']<CB[k+1]]
    if g: G.append(g)
print('groups',len(G),[len(g) for g in G])
CL=[]; parts=[]
for g in G:
    za=S[g[0]]['z']-dz/2; zb=S[g[-1]]['z']+dz/2
    P=smooth(S[g[len(g)//2]]['E']) if len(g)>=3 else S[g[0]]['E']
    CL.append((za,zb,P,len(g)>=3)); parts.append(prism(P,za,zb+0.002))
P0=CL[0][2]
parts.append(prism(P0,-FOOT-0.5,0.0))
E2=M.batch_boolean(parts,m3.OpType.Add)
dev=[S[g[len(g)//2]]['E'].hausdorff_distance(c[2]) for g,c in zip(G,CL) if c[3]]
print('max outline change mm',round(max(dev),3),'per course',[round(v,2) for v in dev])
s0=S[0]
CORE=stack(S,fn=lambda s:s['E'].buffer(-1.0),extra=[prism(s0['E'].buffer(-1.0),-FOOT,0.0)])
HOLE=D['inner']
zn=8.0
for d in D['doors']: zn=min(zn,d['z0']-0.5)
ROOF0=stack(S,fn=lambda s_: s_['roof'].union(s_['E'].difference(HOLE)).buffer(0) if s_['z']<zn else s_['roof'],extra=[prism(clipg(P0.difference(HOLE)),-FOOT,0.0)])
BIGB=M.cube([1e4,1e4,ZT+FOOT]).translate([-5e3,-5e3,-FOOT])
E2t=E2^BIGB
ROOF2=(ROOF0^CORE)+(E2t-CORE)
FILL=stack(S,fn=lambda s:s['fill'])
print('roof cm3',round(ROOF2.volume()/1000,2),'parts',len(ROOF2.decompose()),'fill cm3',round(FILL.volume()/1000,3))
sv(E2,'E2'); sv(ROOF2,'ROOF2'); sv(FILL,'FILL')
pickle.dump(CL,open(W+'courses.pkl','wb'))
# ---- joints from bricks (outer face), projected onto clean course outlines
def prep(ms):
    ms=[m.copy() for m in ms]
    for m in ms: m.apply_translation([-CX,-CY,-ZRm]); m.apply_scale(K)
    return ms
BR=prep([m for k in CFG['bricks'] for m in out[k]])
def sec(m,z):
    sg=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z])
    if not len(sg): return None
    bl=unary_union([LineString([tuple(a[:2]),tuple(b[:2])]) for a,b in sg]).buffer(0.08,join_style=2)
    g=unary_union([Polygon(p.exterior).buffer(-0.08,join_style=2) for p in getattr(bl,'geoms',[bl])])
    return g if not g.is_empty else None
def course_of(z):
    for k,c in enumerate(CL):
        if c[0]<=z<c[1]: return k
    return None
pts=[]
for m in BR:
    zm=(m.bounds[0,2]+m.bounds[1,2])/2; k=course_of(zm)
    if k is None: continue
    g=sec(m,zm)
    if g is None: continue
    ext=CL[k][2].exterior
    seg=ext.intersection(g.buffer(0.35))
    for s_ in [s_ for s_ in getattr(seg,'geoms',[seg]) if s_.geom_type=='LineString' and s_.length>0.5]:
        c=list(s_.coords)
        for q in (c[0],c[-1]): pts.append((q[0],q[1],k))
pts=np.array(pts); print('endpoints',len(pts))
used=np.zeros(len(pts),bool); JJ=[]
for i in range(len(pts)):
    if used[i]: continue
    d=np.hypot(pts[:,0]-pts[i,0],pts[:,1]-pts[i,1]); kk=np.where((d<1.2)&(pts[:,2]==pts[i,2])&(~used))[0]
    used[kk]=True
    if len(kk)>=2: JJ.append(pts[kk].mean(0))
J=[]
HPb=HP.boundary if HP is not None else None
for x,y,kf in JJ:
    k=int(round(kf)); za,zb,P,_=CL[k]; ext=P.exterior; p=Point(x,y)
    if HPb is not None and HPb.distance(p)<1.5: continue      # no joint ridge on the cut face
    s=ext.project(p); q=ext.interpolate(s)
    a=ext.interpolate(s+0.4); b=ext.interpolate(s-0.4); t=np.array([a.x-b.x,a.y-b.y]); t/=np.linalg.norm(t); n=np.array([t[1],-t[0]])
    if Point(q.x+n[0],q.y+n[1]).within(P): n=-n
    depth=0.0
    if k+1<len(CL):
        Pn=CL[k+1][2]
        for dd in np.arange(0.05,10,0.05):
            if Point(q.x-n[0]*dd,q.y-n[1]*dd).within(Pn): depth=dd; break
    # skip joints inside a door opening
    if any(d['rect'].distance(Point(q.x,q.y))<0.3 and d['z0']-0.5<(za+zb)/2<d['z1']+0.5 for d in D['doors']): continue
    J.append(dict(k=k,s=s,p=(q.x,q.y),n=n,t=t,zb=za,zt=zb,depth=depth))
J.sort(key=lambda j:(j['k'],j['s'])); JD=[]
for j in J:
    if JD and JD[-1]['k']==j['k'] and np.hypot(*(np.array(JD[-1]['p'])-np.array(j['p'])))<3.0: continue
    JD.append(j)
print('joints',len(JD),'per course',[sum(1 for j in JD if j['k']==k) for k in range(len(CL))])
pickle.dump(JD,open(W+'joints.pkl','wb'))
print('time',round(time.time()-t0))
