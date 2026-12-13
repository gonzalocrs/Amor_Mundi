from g_common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D=loadS()
names=['roof_rockite_reference','inner_skin','plug','base_ring']+[f'cup_{k}' for k in range(1,5)]
col={'roof_rockite_reference':'#bdbdbd','inner_skin':'#4a7fd0','plug':'#f0c060','base_ring':'#7fd3a3'}
for k in range(1,5): col[f'cup_{k}']=['#d9704a','#b05a9a','#5aa0b0','#8aa040'][k-1]
F={n:L('F_'+n) for n in names}
def polys(o,axis,v):
    # slice manifold with plane axis=v ; returns list of (xs,ys) in plane coords
    if axis=='z': cs_=o.slice(v)
    elif axis=='x': cs_=o.rotate([0,-90,0]).slice(-v) if False else M(o.to_mesh()).rotate([0,90,0]).slice(-v)
    else: cs_=o.rotate([-90,0,0]).slice(v)
    return cs_.to_polygons()
def cut(axis,v,ax,title):
    for n,o in F.items():
        try:
            if axis=='z': P=o.slice(v).to_polygons(); tr=lambda p:(p[:,0],p[:,1])
            elif axis=='x':
                P=o.rotate([0,90,0]).slice(-v).to_polygons(); tr=lambda p:(p[:,1],p[:,0])   # (y, z)
            else:
                P=o.rotate([90,0,0]).slice(v).to_polygons(); tr=lambda p:(p[:,0],-p[:,1])  # (x, z)
        except Exception as e: continue
        for p in P:
            p=np.array(p); 
            if len(p)<3: continue
            x,y=tr(p); ax.fill(x,y,color=col[n],ec='k',lw=0.3,alpha=0.9)
    ax.set_aspect('equal'); ax.set_title(title,fontsize=9)
jobs=[('z',1.0,'plan 1 mm above ring top'),('z',10.0,'plan 10 mm up'),('x',0.0,'section x=0'),('y',0.0,'section y=0')]
for d in D['doors']:
    c=d['rect'].centroid; n=d['n']
    jobs.append(('x',c.x,'section through door (x)') if abs(n[1])>abs(n[0]) else ('y',c.y,'section through door (y)'))
    jobs.append(('z',(d['z0']+d['z1'])/2,'plan at door mid-height'))
if HP is not None:
    v=(CFG['cut']['x']-CFG['CX'])*K; jobs.append(('x',v-0.3 if CFG['cut']['keep']=='lt' else v+0.3,'section just inside the cut'))
fig,axs=plt.subplots(int(math.ceil(len(jobs)/2)),2,figsize=(14,6*math.ceil(len(jobs)/2)))
for ax,(a,v,t) in zip(axs.flat,jobs): cut(a,v,ax,f'{NAME}: {t} ({a}={v:.1f} mm)')
plt.tight_layout(); plt.savefig(OUT+f'check_sections_{NAME}.png',dpi=90)
print('saved',OUT+f'check_sections_{NAME}.png')
