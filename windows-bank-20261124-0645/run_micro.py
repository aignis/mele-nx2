from pathlib import Path
import subprocess,os,json,csv
p=Path(__file__).resolve().parent;results=[]
for kind in ['workgroup','wave']:
 d=p/'micro'/kind
 r=subprocess.run([r'C:\VulkanSDK\1.4.363.0\Bin\spirv-val.exe','--target-env','vulkan1.3',str(d/'micro32.spv')],capture_output=True,text=True,timeout=15);assert r.returncode==0,r.stderr
 env=dict(os.environ,VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation')
 r=subprocess.run([str(p/'run_micro.exe'),str(d/'micro32.spv')],cwd=d,env=env,capture_output=True,text=True,timeout=55);(d/'windows-stdout.log').write_text(r.stdout);(d/'windows-stderr.log').write_text(r.stderr);assert r.returncode==0
 rows=list(csv.DictReader((d/'lanes.tsv').open(),delimiter='\t'));assert len(rows)==576
 groups={}
 for x in rows:groups.setdefault((x['repeat'],x['positive_lane']),[]).append(x)
 for x in rows:
  cpu_or=int(any(int(t['input'])>0 for t in groups[(x['repeat'],x['positive_lane'])]))
  assert int(x['result'])==cpu_or
  assert int(x['read_lane40'])==1040
  assert int(x['subgroup_size'])==32 and int(x['num_subgroups'])==2
  assert int(x['subgroup_lane'])==int(x['lane'])%32
 assert 'VUID-' not in r.stdout+r.stderr and 'Validation Error' not in r.stdout+r.stderr
 results.append(dict(kind=kind,pass_all=True,cases=9,lane_results=576,subgroup_size=32,num_subgroups=2,read_lane40=1040,positive_lanes=[-1,8,40],spirv_val=0,vulkan_errors=0));(p/'micro-results.json').write_text(json.dumps(results,indent=2))
