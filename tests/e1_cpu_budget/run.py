#!/usr/bin/env python3
import argparse,json,os,pathlib,statistics,subprocess
p=argparse.ArgumentParser();p.add_argument('--artifacts',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
r=pathlib.Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';d=r/'tests/e1_cpu_budget';b=a.out.resolve();b.mkdir(parents=True,exist_ok=True)
def run(c):subprocess.run(c,check=True)
run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pthread','-I'+str(s),str(d/'accounting.c'),'-o',str(b/'accounting')]);run([str(b/'accounting')])
for mode in ('off','on'):
 flags=['-DLIFT_CPU_BUDGET'] if mode=='on' else []
 run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I'+str(s),*flags,str(d/'bench.c'),'-o',str(b/mode)])
 run(['cc','-std=gnu11','-O2','-fshort-wchar','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-I'+str(s),'-I'+str(r/'runtime/bare'),'-I'+str(a.artifacts.resolve()/'out/codex-imports/final'),*flags,str(d/'fast_map.c'),str(s/'lift_dispatch.c'),str(d/'fast_targets.c'),'-Wl,--gc-sections','-o',str(b/('map-'+mode))]);run([str(b/('map-'+mode))])
cpu=min(os.sched_getaffinity(0));rows=[]
for mode in ('off','on','on','off','off','on'):
 c=['taskset','-c',str(cpu),str(b/mode)];v=json.loads(subprocess.check_output(c,text=True));v['mode']=mode;rows.append(v)
assert len({x['checksum'] for x in rows})==1
result={'cpu':cpu,'runs':rows,'median_off_ns':statistics.median(x['ns'] for x in rows if x['mode']=='off'),'median_on_ns':statistics.median(x['ns'] for x in rows if x['mode']=='on')};result['overhead_percent']=(result['median_on_ns']/result['median_off_ns']-1)*100;(b/'ab.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
