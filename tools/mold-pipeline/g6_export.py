from g_common import *
t0=time.time()
D=loadS(); CL=pickle.load(open(W+'courses.pkl','rb')); P0=CL[0][2]
ROOF=L('ROOFR'); SKIN=L('SKIN'); PLUG=L('PLUG'); Q=[L(f'Q{k}') for k in range(1,5)]
RH=D.get('RH',0.40*K); print('ring height mm',round(RH,2))
RING=M.extrude(cs(clipg(D['ring'])),RH).translate([0,0,-RH])
RING=RING-M.extrude(cs(P0.buffer(0.2,join_style=1)),FOOT+0.3+1).translate([0,0,-FOOT-0.3])
RING,rp=biggest(RING); print('ring parts',rp)
def clean(o):
    t=tm(o); t.merge_vertices(); t.remove_unreferenced_vertices()
    try: o=M(m3.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
    except Exception as e: print('clean failed',e)
    return biggest(o)
ROOF,rpp=clean(ROOF.simplify(0.02)); print('roof parts',rpp)
def fin(o,simp):
    o=o.simplify(simp)-ROOF
    o,pp=clean(o); o,pp2=clean(o); return o,pp
res={}
for k,q in enumerate(Q):
    o,pp=fin(q,0.02); res[f'cup_{k+1}']=o; print('cup',k+1,pp)
o,pp=fin(SKIN,0.03); res['inner_skin']=o; print('skin',pp)
res['plug']=clean(PLUG.simplify(0.05))[0]; res['base_ring']=clean(RING.simplify(0.02))[0]; res['roof_rockite_reference']=ROOF
for n,o in res.items():
    tm(o).export(OUT+n+'.stl'); sv(o,'F_'+n)
print('exported',round(time.time()-t0))
