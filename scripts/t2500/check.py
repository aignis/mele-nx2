"""Read-only viability gate for existing Thor backend routes; no device execution."""
from pathlib import Path
import hashlib,json,subprocess
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2500';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
paths=set(R.glob('out/*/identity.json'))|set(R.glob('out/*/thor/identity.json'))|set(R.glob('out/*/thor-manifest.json'))|set(R.glob('out/*/thor/thor-manifest.json'))
for p in sorted(paths):
 try:
  x=json.loads(p.read_text());selected=x.get('selected',{}).get('thor',{})
  if not selected and 'thor' in p.name:selected={a['path']:a['sha256'] for a in x.get('retained_inputs',[])}
  if not selected:continue
  matches=[s for s in selected if any(n in s.lower() for n in ('videocore','backend.cpp.o','lift_videocore_bridge','vulkan'))]
  rows.append(dict(path=str(p.relative_to(R)),sha256=sha(p),inputs=len(selected),renderer_inputs=matches))
 except (ValueError,KeyError,TypeError):continue
assert rows
artifacts=[]
for rel in ['out/t2438-f4-thor/thor.elf','out/t2495-compose22/thor/thor.elf']:
 p=R/rel;linux='/mnt/v/'+str(p)[3:].replace('\\','/')
 nm=subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm','-C',linux],text=True)
 (O/(p.parent.name+'-symbols.txt')).write_text(nm)
 needles=['ApiFifo','CapturedSubmit','lift_render_set_sink','bridge_sink','lift_vc_init','lift_vc_submit']
 artifacts.append(dict(path=rel,sha256=sha(p),backend_symbols={n:n in nm for n in needles},shim_symbols=[s for s in ['me1_gnm_dispatch','_shim_sceVideoOutSubmitFlip','vo_flips'] if s in nm]))
assert artifacts[0]['sha256']==artifacts[1]['sha256']
assert not any(any(a['backend_symbols'].values()) for a in artifacts)
report=dict(task='T2500',status='INCOMPATIBLE_EXISTING_THOR_CPU_ROUTE',artifacts=artifacts,inventory=rows,renderer_routes=[r for r in rows if r['renderer_inputs']],device_executed=False,production_changed=False,protocol=dict(map='MapNOR01',stabilization_seconds=30,windows=3,window_seconds=60,executed=False),reason='F4 and T2495 Thor binaries are identical and contain no backend/FIFO/sink symbols. GNM and SubmitFlip shims are CPU-path witnesses only.',limits=['Inventory covers canonical out top-level and thor subdirectory manifests/identities, not unrecorded external builds.','No renderer port, compilation, bank rerun or device measurement performed.','No SubmitFlip throughput, CPU/frame delta or TID/ticket overlap can be attributed to 2.2 through this route.','b845b79d remains the final T2486 evidence delivery.'])
(O/'viability.json').write_text(json.dumps(report,indent=2)+'\n')
m=W/'metadata/tasks/T2500';m.mkdir(parents=True,exist_ok=True);(m/'viability.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'], 'inventories',len(rows),'renderer_matches',len(report['renderer_routes']), 'ELF',artifacts[0]['sha256'])
