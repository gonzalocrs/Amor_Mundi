from g_common import *
import rhino3dm as r
f=r.File3dm.Read(CFG['src'])
Ly={i:l for i,l in enumerate(f.Layers)}
out={}; miss=0
for o in f.Objects:
    lay=Ly[o.Attributes.LayerIndex]; nm=lay.FullPath; g=o.Geometry
    V=[];F=[];off=0
    if isinstance(g,r.Brep):
        ms=[g.Faces[i].GetMesh(r.MeshType.Any) for i in range(len(g.Faces))]
    elif isinstance(g,r.Mesh): ms=[g]
    elif isinstance(g,r.Extrusion):
        ms=[g.GetMesh(r.MeshType.Any)]
    else: continue
    for m in ms:
        if m is None: miss+=1; continue
        v=np.array([[p.X,p.Y,p.Z] for p in m.Vertices])
        for k in range(len(m.Faces)):
            q=m.Faces[k]; F.append([q[0]+off,q[1]+off,q[2]+off])
            if q[2]!=q[3]: F.append([q[0]+off,q[2]+off,q[3]+off])
        V.append(v); off+=len(v)
    if V: out.setdefault(nm,[]).append(trimesh.Trimesh(np.vstack(V),np.array(F),process=False))
print('faces without mesh',miss)
for nm,pth in CFG.get('extra_stl',{}).items():
    if os.path.exists(pth): out[nm]=[trimesh.load(pth)]; print('loaded',pth)
    else: print('MISSING',pth)
# drop layers whose objects had no mesh at all is automatic; warn about rib layers without mesh

for k,v in sorted(out.items()):
    b=np.array([m.bounds for m in v]); print(f'{k!r}: {len(v)} obj, {sum(len(m.faces) for m in v)} tris, x {b[:,0,0].min():.2f}..{b[:,1,0].max():.2f} y {b[:,0,1].min():.2f}..{b[:,1,1].max():.2f} z {b[:,0,2].min():.2f}..{b[:,1,2].max():.2f}')
pickle.dump(out,open(W+'layers.pkl','wb'))
