from pathlib import Path
import subprocess,json,hashlib,shlex,sys,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2769';O.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];git=lambda *a:subprocess.check_output(G+list(a));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());base='1322890a6d28708e1c55879b2825b3227c39711c';head=git('rev-parse','HEAD').decode().strip()
def tree(c):
 return {p.split('\t',1)[1]:p.split('\t',1)[0].split()[2]for p in git('ls-tree','-r',c,'runtime','renderer').decode().splitlines()}
a=tree(base);b=tree(head);different=[p for p,h in a.items()if b.get(p)!=h];assert not different,different
extras=sorted(set(b)-set(a));assert all(p.startswith(('runtime/switch/source/lift_calibration','runtime/switch/source/t2736/'))for p in extras),extras
for p,h in a.items():
 raw=(W/p).read_bytes();variants=[raw]+([]if b'\0'in raw else[raw.replace(b'\r\n',b'\n')]);assert h in {hashlib.sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()for v in variants},p
ref=R/'out/t2643/identity.json';assert sha(ref)=='40103e1de28d698c72dd1afc42f2948250d32c7a428cb0c195f369eb13f6e970';d=read(ref);selected=d['selected']['switch'];assert len(selected)==538
for p,h in selected.items():assert sha(p)==h,p
for p in selected:assert not any(t in p for t in ['/t2734/','/t2736/','/t2745/','/t2760/','/t2763/','/t2766/']),p
cmd=d['commands']['switch'].copy();assert all(x in cmd for x in selected);cmd[cmd.index('-o')+1]=str(O/'performance.elf');cmd=[('-Wl,-Map,'+str(O/'performance.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
# Three shared hooks are the complete source delta removed from diagnostic integration.
objects=[]
for name in ['runtime_lift','lift_hle_io','lift_overlay']:
 p=next(x for x in selected if x.endswith('/'+name+'.o'));symbols=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',p],text=True);assert 'lift_calibration_'not in symbols and 'r0v3_'not in symbols
 objects.append(dict(name=name,path=p,sha256=selected[p],active_diagnostic_symbols=False))
rec=dict(task='T2769',status='PERFORMANCE_BASE_PREPARED_NO_LINK_EXECUTED',source_commit=head,accepted_source=base,accepted_nro='out/t2643/F4-V1-T2592-ME1.nro',accepted_nro_sha256='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632',baseline_paths_compared=len(a),baseline_blob_differences=different,inactive_extra_sources_preserved=extras,selected_count=len(selected),selected=selected,affected_objects=objects,command=cmd,diagnostic_preservation=dict(calibration='entrega/2766-calibration-visible and out/t2766; own two-object delta in out/t2766/delta.json',CP='entrega/2760-cp-paused and out/t2760; pinned coherent input delta retained; not selected here'),future_semaphore_policy='Exact accepted inputs only. No wildcard source/object scanning or inherited diagnostic runtime/renderer. A semaphore candidate must start from this recipe and introduce a reviewed explicit replacement manifest with source/compile receipts; this guard rejects altered baseline sources/inputs. No semaphore changes included now.',limits='Inherited hashes identify accepted objects, not a new global source-to-object provenance claim. No NRO/Thor/FTP or approved probe changes.')
(O/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n');(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\npython3 '+shlex.quote(str(W/'scripts/t2769/prepare.py'))+' --run-link\n')
if '--run-link'in sys.argv:
 os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env']);p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);sys.exit(p.returncode)
print(rec['status'],'source_paths',len(a),'selected',len(selected),'extras_inactive',len(extras))
