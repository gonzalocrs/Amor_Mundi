from g_common import *
t0=time.time()
D=loadS(); S=D['S']; ZT=D['ZT']
Wd=1.0; DP=0.5
ROOF0=L('ROOF2'); E=L('E2'); FILL0=L('FILL')
BL=[]
for d in D['doors']:
    f=FILL0^M.extrude(cs(d['rect']),1000).translate([0,0,-500]); n=np.array(d['n'])
    BL.append(M.batch_boolean([f]+[f.translate([*(n*s_),0]) for s_ in (-0.3,0.3,0.6,0.9)],m3.OpType.Add))
FILL=M.batch_boolean(BL,m3.OpType.Add) if BL else M()
if BL: sv(FILL,'FILLX')
R=pickle.load(open(W+'joints.pkl','rb')); RG=[]; MATCH=[]
for r in R:
    p=np.array(r['p']); n=np.array(r['n']); t=np.array(r['t']); e=0.3
    a=p+e*n+Wd/2*(1+e/DP)*t; b=p+e*n-Wd/2*(1+e/DP)*t; c=p-DP*n
    z0=r['zb']
    RG.append(M.hull_points([[*a,z0],[*b,z0],[*c,z0],[*a,r['zt']],[*b,r['zt']],[*c,r['zt']]]))
    if r['depth']>0.3:
        q=p-r['depth']*n
        nxt=[np.array(j['p']) for j in R if j['k']==r['k']+1]
        if nxt:
            m_=min(nxt,key=lambda v:np.hypot(*(v-q)))
            if np.hypot(*(m_-q))<2.5: q=m_; MATCH.append(1)
            else: MATCH.append(0)
        pe=p+e*n; u=q-p; u/=np.linalg.norm(u); w=np.array([-u[1],u[0]]); hw=Wd/2*(1+0.3/DP); zt=r['zt']
        RG.append(M.hull_points([[*(pe+hw*w),zt+0.3],[*(pe-hw*w),zt+0.3],[*(q+hw*w),zt+0.3],[*(q-hw*w),zt+0.3],[*p,zt-DP],[*q,zt-DP]]))
print('tread grooves matched',sum(MATCH),'of',len(MATCH))
RIDGE=(M.batch_boolean(RG,m3.OpType.Add)^E)-FILL
ROOF=ROOF0-RIDGE-FILL
print('ridges',len(RG),'roof cm3',round(ROOF.volume()/1000,2),'parts',len(ROOF.decompose()))
Ev=E.to_mesh().vert_properties[:,:3]
H=M.hull_points(Ev.tolist())
GR=2.4; ZTOP=ZT+2.0
sl=[]
for z0 in np.arange(ZR,ZTOP,0.4):
    h=min(0.4,ZTOP-z0); zz=min(max(z0,ZR+0.01),ZT-0.01)
    sl.append(M.extrude(H.slice(zz).offset(GR,m3.JoinType.Round,circular_segments=24),h+0.01).translate([0,0,z0]))
G=M.batch_boolean(sl,m3.OpType.Add)
CUP,cp=biggest((G-E)+RIDGE); print('cup parts',cp)
# corner directions from the (uncut) ring outline
rb=D['ring'].envelope.exterior.coords[:4]
diag=sorted([math.atan2(y,x)%(2*math.pi) for x,y in rb])
print('corner angles deg',[round(math.degrees(a),1) for a in diag])
BIG=1000
def sector(a,b):
    if b<a: b+=2*math.pi
    return poly([[0,0]]+[[BIG*math.cos(t),BIG*math.sin(t)] for t in np.linspace(a,b,9)])
band=[]
for z0 in np.arange(ZR,ZTOP,1.0):
    h=min(1.0,ZTOP-z0); zz=min(max(z0+h/2,ZR+0.05),ZT-0.05); s=H.slice(zz)
    band.append(M.extrude(s.offset(GR+7.5,m3.JoinType.Round,circular_segments=24)-s.offset(GR-1.0,m3.JoinType.Miter),h+0.01).translate([0,0,z0]))
band=M.batch_boolean(band,m3.OpType.Add)
fl=[]; Hz=ZTOP-ZR; SE={}
for th in diag:
    u=np.array([math.cos(th),math.sin(th)]); v=np.array([-u[1],u[0]])
    f=M.extrude(poly([-1*u+3*v,400*u+3*v,400*u-3*v,-1*u-3*v]),Hz).translate([0,0,ZR])^band
    for zh in [ZR+0.25*Hz,ZR+0.75*Hz]:
        zz=min(max(zh,ZR+0.05),ZT-0.05); P=np.array([p for c in H.slice(zz).to_polygons() for p in c]); se=(P@u).max()+GR
        c0=(se+4.0)*u
        pil=M.cylinder(20,0.85,0.85,24,True).rotate([90,0,0]).rotate([0,0,math.degrees(th)]).translate([*c0,zh])
        clr=M.cylinder(10,1.2,1.2,24,True).rotate([90,0,0]).rotate([0,0,math.degrees(th)]).translate([*(c0+5*v),zh])
        f=f-pil-clr
    fl.append(f)
    P=np.array([p for c in H.slice(ZR+0.05).to_polygons() for p in c]); SE[th]=float((P@u).max()+GR)
CUPF=M.batch_boolean([CUP]+fl,m3.OpType.Add)-E+RIDGE
# door blocks go with the quarter of their face
Q=[]; NRM=[]
for k in range(4):
    a=diag[k]; b=diag[(k+1)%4]
    sec_=M.extrude(sector(a,b),1000).translate([0,0,-500])
    p,pp=biggest(CUPF^sec_)
    mid=(a+(b if b>a else b+2*math.pi))/2; nrm=np.array([math.cos(mid),math.sin(mid)])
    nrm=np.round(nrm) if abs(abs(nrm[0])-abs(nrm[1]))>0.3 else nrm
    for d in D['doors']:
        c=np.array(d['rect'].centroid.coords[0]); ang=math.atan2(c[1],c[0])%(2*math.pi)
        aa,bb=a,(b if b>a else b+2*math.pi)
        if aa<=ang<=bb or aa<=ang+2*math.pi<=bb:
            blk=FILL^M.extrude(cs(d['rect']),1000).translate([0,0,-500])
            p=p+blk; print('quarter',k+1,'gets door block',round(blk.volume(),1),'mm3, door n',np.round(d['n'],2),'quarter n',np.round(nrm,2))
    p,pp=biggest(p); Q.append(p); NRM.append(nrm.tolist())
    print('quarter',k+1,'g',round(p.volume()/1000*1.24,1),'parts',pp)
for k,q in enumerate(Q): sv(q,f'Q{k+1}')
sv(ROOF,'ROOFR')
pickle.dump(dict(SE={float(k):v for k,v in SE.items()},diag=diag,NRM=NRM),open(W+'se.pkl','wb')); print('stage cup done',round(time.time()-t0))
