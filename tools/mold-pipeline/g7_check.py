from g_common import *
D=loadS(); X=pickle.load(open(W+'se.pkl','rb'))
F={n:L('F_'+n) for n in ['roof_rockite_reference','inner_skin','plug','base_ring']+[f'cup_{k}' for k in range(1,5)]}
ROOF=F['roof_rockite_reference']; SKIN=F['inner_skin']; PLUG=F['plug']; RING=F['base_ring']; Q=[F[f'cup_{k}'] for k in range(1,5)]
print('pieces (should be 1 each):',{n:len(o.decompose()) for n,o in F.items()})
CUPU=M.batch_boolean(Q,m3.OpType.Add)
for n,a,b in [('roof_cup',ROOF,CUPU),('roof_skin',ROOF,SKIN),('roof_plug',ROOF,PLUG),('plug_cup',PLUG,CUPU),('plug_skin',PLUG,SKIN),('skin_cup',SKIN,CUPU),('roof_ring',ROOF,RING),('plug_down_cup(should be >0)',PLUG.translate([0,0,0.05]),CUPU)]:
    print(n,round((a^b).volume(),3))
for k,q in enumerate(Q):
    d=np.array([*X['NRM'][k],0])
    print('quarter',k+1,'n',np.round(d,2),'lock',round(max((q.translate((d*s).tolist())^ROOF).volume() for s in [0.25,0.5,1,2,4,8]),2))
for k in range(4):
    for j in range(k+1,4): 
        v=(Q[k]^Q[j]).volume()
        if v>0.01: print('quarters overlap',k+1,j+1,round(v,2))
print('roof g powder',round(ROOF.volume()/1000*1.47),'water g',round(ROOF.volume()/1000*1.47*0.28))
for n,o in F.items():
    t=tm(o); print(n,'watertight',t.is_watertight,'bbox mm',np.round(t.bounds[1]-t.bounds[0],1),'PLA g solid',round(o.volume()/1000*1.24,1))
# sliver check: thin parts -> min thickness via inward offset survival per piece (coarse)
