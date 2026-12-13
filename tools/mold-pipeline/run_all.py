# usage: python run_all.py NAME   (runs every stage, stops on first error)
import subprocess,sys,time,os
here=os.path.dirname(os.path.abspath(__file__)); n=sys.argv[1]
for st in ['g1_extract','g2_slices','g3_clean','g4_cup','g5_skinplug','g6_export','g7_check','g8_pics']:
    t=time.time(); print('=====',st,flush=True)
    r=subprocess.run([sys.executable,os.path.join(here,st+'.py'),n])
    print('=====',st,'exit',r.returncode,round(time.time()-t),'s',flush=True)
    if r.returncode: sys.exit(r.returncode)
