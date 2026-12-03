"""Verify actual link map and unchanged configuration; never execute ELF."""
from pathlib import Path
import sys,json,subprocess,datetime,shutil
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2352'))
from compose import ROOT,read,sha,check
out=Path(sys.argv[1]);m=read(out/'identity.json');corpus=read(ROOT/'out/t2354-f41/delivery-manifest.json')['targets']['thor']
for group in ('frozen','selected'):
 for path,h in m[group]['thor'].items():check(path,h)
loads={line[5:].strip() for line in (out/'thor.map').read_text().splitlines() if line.startswith('LOAD ')}
assert set(m['selected']['thor'])<=loads
rows=corpus['objects']+corpus['support'];assert len(rows)==467
wanted={x['path'] for x in rows};assert wanted<=loads
for path in loads:
 name=Path(path).name
 if name.startswith('code_') or name in ('guest_modules_synth.o','dispatch_gen.o','thor-dispatch_gen.o'):assert path in wanted,path
cfg=read(W/'metadata/tasks/T2330/verification.json')['configuration'];check(cfg['asset'],cfg['sha256']);assert Path(cfg['asset']).read_bytes()==b'0\n'
header=subprocess.check_output(['aarch64-linux-gnu-readelf','-h',str(out/'thor.elf')],text=True);assert 'AArch64' in header
runtime={p:h for p,h in m['selected']['thor'].items() if p not in wanted}
result=dict(task='T2385',integration_base='2eb5df455b7f4e086a3a24eeda6a9637735d3591',status='LINKED_IDENTITY_MAP_PASS_NOT_RUN',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),corpus=466,dispatch=1,total_inputs=513,runtime_inputs=len(runtime),runtime=runtime,configuration=cfg,artifacts={n:dict(sha256=sha(out/n),bytes=(out/n).stat().st_size) for n in ['thor.elf','thor.map','identity.json','thor-manifest.json','probe-proof.json','run-thor.sh']},space_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},limitations=['Inherited runtime conserved by hash, source-to-object provenance not re-established','No relaxed game execution, no THOR-2, no SD delivery','4.2 remains pending; delta receipt gate prepared'])
(out/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS_T2385_LINK_MAP_IDENTITY_NOT_RUN',len(runtime))
