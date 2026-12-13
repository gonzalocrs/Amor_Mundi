from g_common import *
t0=time.time()
D=loadS(); S=D['S']; ZT=D['ZT']
X=pickle.load(open(W+'se.pkl','rb')); diag=X['diag']; SE=X['SE']
SK=0.8; GAP=0.4
HOLE=D['inner']; s0=S[0]
zn=8.0
for d in D['doors']: zn=min(zn,d['z0']-0.5)
skin_sl=[]; plug_sl=[]
for s in [dict(z=zz,body=clipg(HOLE),foot=True) for zz in np.arange(ZR+dz/2,0,dz)]+S:
    zb=s['z']-dz/2; b=s['body'].simplify(0.02)
    if not s.get('foot') and s['z']<zn: b=b.intersection(HOLE).buffer(0)
    if b.is_empty: continue
    inner=b.buffer(-SK,join_style=1)
    if zb>=ZT-SK: inner=Polygon()
    c=cs(b.difference(inner))
    if c: skin_sl.append(M.extrude(c,dz+0.002).translate([0,0,zb]))
    if zb<ZT-SK-0.5:
        c2=cs(b.buffer(-SK-GAP,join_style=1))
        if c2: plug_sl.append(M.extrude(c2,dz+0.002).translate([0,0,zb]))
SKIN=M.batch_boolean(skin_sl,m3.OpType.Add)
if os.path.exists(W+'FILLX.npz'): SKIN=SKIN-L('FILLX')
SKIN,sp=biggest(SKIN); print('skin g',round(SKIN.volume()/1000*1.24,1),'parts',sp)
PB=M.batch_boolean(plug_sl,m3.OpType.Add)
b0=clipg(s0['body']).buffer(-SK-GAP,join_style=1)
parts=[PB,M.extrude(cs(b0),6.0).translate([0,0,ZR-6.0])]
E0=clipg(s0['E'])
for th in diag:
    u=np.array([math.cos(th),math.sin(th)]); v=np.array([-u[1],u[0]])
    se=SE[float(th)] if float(th) in SE else SE[min(SE,key=lambda k:abs(k-th))]
    s1=se+7.5+2.0
    ro=max(d for d in np.arange(0,200,0.05) if Point(*(d*u)).within(E0.buffer(0.01)))
    parts.append(M.extrude(poly([10*u+4*v,s1*u+4*v,s1*u-4*v,10*u-4*v]),3.0).translate([0,0,ZR-6.0]))
    parts.append(M.extrude(poly([(ro+0.3)*u+4*v,s1*u+4*v,s1*u-4*v,(ro+0.3)*u-4*v]),3.0).translate([0,0,ZR-3.0]))
    for sg in (1,-1):
        c=[(se+0.5)*u+sg*3.5*v,s1*u+sg*3.5*v,s1*u+sg*5.5*v,(se+0.5)*u+sg*5.5*v]
        parts.append(M.extrude(poly(c),9.0).translate([0,0,ZR-6.0]))
    print('corner',round(math.degrees(th),1),'ro',round(ro,2),'se',round(se,2))
PLUG,pp=biggest(M.batch_boolean(parts,m3.OpType.Add)); print('plug parts',pp,'plug g solid',round(PLUG.volume()/1000*1.24,1))
sv(SKIN,'SKIN'); sv(PLUG,'PLUG'); print('stage skin/plug done',round(time.time()-t0))
