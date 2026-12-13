from g_common import *
t0=time.time()
out=pickle.load(open(W+'layers.pkl','rb'))
CX,CY,ZRm=CFG['CX'],CFG['CY'],CFG['ZR']
def prep(ms):
    ms=[m.copy() for m in ms]
    for m in ms: m.apply_translation([-CX,-CY,-ZRm]); m.apply_scale(K)
    return ms
def get(keys): return prep([m for k in keys for m in out[k]])
if CFG.get('auto'):
    ks=list(out.keys()); low={k:k.lower() for k in ks}
    CFG['ribs']=[k for k in ks if 'rib' in low[k].split('::')[-1] and 'ring' not in low[k].split('::')[-1]]
    CFG['ring']=[k for k in ks if 'base ring' in low[k]]
    skip=lambda k: k in CFG['ribs'] or k in CFG['ring'] or 'column' in low[k] or 'footing' in low[k]
    CFG['pieces']=[k for k in ks if not skip(k)]
    CFG['bricks']=[k for k in CFG['pieces'] if 'brick' in low[k].split('::')[-1] or 'top course' in low[k].split('::')[-1] and 'thicken' not in low[k]]
    json.dump(CFG,open(W+'cfg_resolved.json','w'),indent=1)
    for n in ['ribs','ring','pieces','bricks']: print(n,CFG[n])
PIECES=get(CFG['pieces']); RIBS=get(CFG['ribs']); RINGP=get(CFG['ring'])
B=0.08; HOLEA=300.0
def sec(m,z):
    if not (m.bounds[0,2]<=z<=m.bounds[1,2]): return None
    sg=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z])
    if not len(sg): return None
    bl=unary_union([LineString([tuple(a[:2]),tuple(b[:2])]) for a,b in sg]).buffer(B,join_style=2)
    ps=[]
    for p in getattr(bl,'geoms',[bl]):
        big=[Polygon(h) for h in p.interiors if Polygon(h).area>HOLEA]
        q=Polygon(p.exterior)
        for h in big: q=q.difference(h.buffer(B,join_style=2))
        ps.append(q.buffer(-B,join_style=2))
    g=unary_union([p for p in ps if p.area>0.05])
    return g if not g.is_empty else None
# doors: plan rect in roof mm + z range
DOORS=[]
for d in CFG.get('doors',[]):
    p1=(np.array(d['p1'])-[CX,CY])*K; p2=(np.array(d['p2'])-[CX,CY])*K
    t=(p2-p1)/np.linalg.norm(p2-p1); n=np.array([-t[1],t[0]]); c=(p1+p2)/2
    if np.dot(n,c)<0: n=-n          # n points outward
    Dp=Polygon([p1-25*n,p2-25*n,p2+25*n,p1+25*n])
    DOORS.append(dict(c=c.tolist(),rect=Dp,z0=(d['sill']-ZRm)*K,z1=(d['head']-ZRm)*K,n=n.tolist(),t=t.tolist(),w=float(np.linalg.norm(p2-p1))))
    print('door w mm',round(DOORS[-1]['w'],2),'z',round(DOORS[-1]['z0'],2),round(DOORS[-1]['z1'],2),'n',np.round(n,3))
O=Point(0,0); ZT=max(m.bounds[1,2] for m in PIECES); zs=np.arange(dz/2,ZT,dz)
def work(z):
    parts=[g for g in (sec(m,z) for m in PIECES) if g is not None]
    Wz=unary_union([p.buffer(0.2,join_style=2) for p in parts]).buffer(-0.2,join_style=2)
    rr=[g for g in (sec(m,z) for m in RIBS) if g is not None]
    return Wz,(unary_union(rr) if rr else None)
if __name__=='__main__':
    import multiprocessing as mp
    with mp.Pool(max(1,min(8,(os.cpu_count() or 2)-1))) as pool: RES=pool.map(work,list(zs),chunksize=4)
    # door depth per slice from the jamb strips, then a running median so course steps don't give fins
    def jamb_u(Wz,d):
        c=np.array(d['c']); t=np.array(d['t']); n=np.array(d['n']); hw=d['w']/2; us=[]
        for sg in (1,-1):
            a=c+sg*(hw+0.15)*t; b=c+sg*(hw+1.2)*t
            piece=Wz.intersection(Polygon([a-25*n,b-25*n,b+25*n,a+25*n]))
            if piece.is_empty: continue
            comps=[g for g in getattr(piece,'geoms',[piece]) if g.geom_type=='Polygon' and g.area>0.05]
            if not comps: continue
            comp=min(comps,key=lambda g:abs(((np.array(g.centroid.coords[0])-c)@n)))
            u=(np.array(comp.exterior.coords)-c)@n; us.append((u.min(),u.max()))
        return (min(q[0] for q in us)-0.05, max(q[1] for q in us)+0.3) if us else None
    for d in DOORS:
        idx=[k for k,z in enumerate(zs) if d['z0']-0.05<z<d['z1']+0.05]
        raw={k:jamb_u(RES[k][0],d) for k in idx}
        good=[k for k in idx if raw[k] is not None]
        U={}
        for k in good:
            win=[raw[q] for q in good if abs(q-k)<=6]
            U[k]=(float(np.median([w[0] for w in win])),float(np.median([w[1] for w in win])))
        d['U']=U
        if U: print('door u0 range',round(min(v[0] for v in U.values()),2),round(max(v[0] for v in U.values()),2),'u1',round(min(v[1] for v in U.values()),2),round(max(v[1] for v in U.values()),2))
    S=[]; room_prev=None
    for kz,(z,(Wz,ru)) in enumerate(zip(zs,RES)):
        fill=Polygon()
        for d in DOORS:
            if kz in d['U']:
                c=np.array(d['c']); t=np.array(d['t']); n=np.array(d['n']); hw=d['w']/2; u0,u1=d['U'][kz]
                f=Polygon([c-hw*t+u0*n,c+hw*t+u0*n,c+hw*t+u1*n,c-hw*t+u1*n]).intersection(Wz.convex_hull)
                fill=fill.union(f)
        if not fill.is_empty: Wz=unary_union([Wz,fill.buffer(0.05)]).buffer(0)
        gs=list(getattr(Wz,'geoms',[Wz]))
        big=max(gs,key=lambda p:Polygon(p.exterior).area)
        E=Polygon(big.exterior)
        holes=[Polygon(h) for p in gs for h in p.interiors if Polygon(h).contains(O)]
        room=min(holes,key=lambda h:h.area) if holes else Polygon()
        if room.is_empty:
            print('NO ROOM at z',round(z,2),'-> using the room of the slice below')
            room=room_prev.intersection(E).buffer(0) if room_prev is not None else room
        room_prev=room
        r=ru.intersection(E) if ru is not None else Polygon()
        E=clipg(E); room=clipg(room); r=clipg(r); fillc=clipg(fill) if not fill.is_empty else Polygon()
        S.append(dict(z=z,E=E,room=room,fill=fillc,roof=unary_union([E.difference(room),r]).buffer(0),body=room.difference(r).buffer(0)))
    # ring
    Ls=[]
    RZ0=min(m.bounds[0,2] for m in RINGP); RZ1=max(m.bounds[1,2] for m in RINGP); RZM=(RZ0+min(RZ1,0.0))/2
    print('ring z mm',round(RZ0,2),round(RZ1,2),'slice at',round(RZM,2))
    for m in RINGP:
        sg=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,RZM]) if m.bounds[0,2]<RZM<m.bounds[1,2] else []
        Ls+=[LineString([tuple(a[:2]),tuple(b[:2])]) for a,b in sg]
    bl=unary_union(Ls).buffer(0.08,join_style=2)
    gs=list(getattr(bl,'geoms',[bl])); big=max(gs,key=lambda p:Polygon(p.exterior).area)
    outer=Polygon(big.exterior).buffer(-0.08,join_style=2)
    holes=[Polygon(h) for p in gs for h in p.interiors if Polygon(h).contains(O)]
    inner=min(holes,key=lambda h:h.area).buffer(0.08,join_style=2)
    ring=outer.difference(inner)
    for d in DOORS: d.pop('U',None)
    # course bounds from brick bottoms
    BR=get(CFG['bricks'])
    zb=sorted(set(round(m.bounds[0,2],1) for m in BR))
    CB=[]
    for v in zb:
        if not CB or v-CB[-1]>1.5: CB.append(v)
    CB=[0.0]+[v for v in CB if v>1.0]+[1e9]
    print('course bounds',CB)
    pickle.dump(dict(S=S,ZT=ZT,ring=ring,RH=-RZ0,inner=inner,doors=DOORS,CB=CB),open(W+'slices.pkl','wb'))
    print('ring',[round(v,2) for v in outer.bounds],'hole',[round(v,2) for v in inner.bounds],'ZT',round(ZT,2))
    for i in [0,len(S)//4,len(S)//2,len(S)-1]:
        s=S[i]; print(round(s['z'],2),'E',[round(v,1) for v in s['E'].bounds],'room',round(s['room'].area,1),'roof',round(s['roof'].area,1))
    print('time',round(time.time()-t0))
