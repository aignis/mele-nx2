"""Prepare Thor object substitutions only, with target reuse evidence; never link/run."""
from pathlib import Path
import json,hashlib,subprocess,shutil,sys,os,struct,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');A=R/'out/t2328-af-variant';C=R/'out/t2382-t2388-fp-candidate';O=R/'out/t2397-thor-fp';B=Path('/tmp/me1-build/t2397-probe')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
os.environ.update(GIT_DIR=str(R/'.git/worktrees/me1-sw2-da9869'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
O.mkdir(exist_ok=False);B.mkdir(parents=True,exist_ok=False)
ref=json.loads((A/'delivery-manifest.json').read_text());m=json.loads((A/'thor-manifest.json').read_text());cand=json.loads((C/'delivery.json').read_text());delta=json.loads((C/'source-delta.json').read_text());assert delta['status']=='PASS_EXACT_199_SITES'
assert sum(r['authorized_sites'] for r in delta['rows'])==199
sw={r['member']:r for r in ref['targets']['switch']['objects']};th={r['member']:r for r in ref['targets']['thor']['objects']};new={r['member']:r for r in cand['objects']};assert sw.keys()==th.keys()==new.keys() and len(new)==466
# T2328 already assembled identical guest source for both targets; prove all hashes.
for name in sw:
 s,t=sw[name],th[name];assert sha(s['path'])==s['sha256']==sha(t['path'])==t['sha256'];assert s['source_sha256']==t['source_sha256']
# A Linux assembly probe validates reuse with the current exact Thor assembler recipe.
probe=new['code_002.o'];src=C/'sources/code_002.s';out=B/'code_002.o';cr=O/'linux-probe.compile.json'
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
cmd=['aarch64-linux-gnu-gcc','-c','-mcpu=cortex-a78c+crypto',str(src),'-o',str(out)]
r,rc,stdout,stderr=compile_with_receipt(object_path=str(out),receipt_path=str(cr),command=cmd,generated_sources=[str(src)]);assert rc==0,stderr
assert sha(out)==sha(probe['path'])==probe['sha256'],'Linux assembler differs; stop reuse'
shutil.copyfile(out,O/'linux-probe-code_002.o')
rows=[];replacements=[]
for name in sorted(new):
 c,t=new[name],th[name];source=C/'sources'/(Path(name).stem+'.s');assert sha(source)==c['source_sha256'];assert sha(c['path'])==c['sha256']
 changed=c.get('changed',False);assert changed==(c['sha256']!=t['sha256'])
 selected=c['path'] if changed else t['path'];data=Path(selected).read_bytes();assert data[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',data,16)==(1,183) and data[7]==0
 require([selected])
 # Existing .rela.text relocation kinds remain ELF AArch64 types used by the Thor reference.
 reloc=subprocess.check_output(['aarch64-linux-gnu-readelf','-rW',selected],text=True)
 oldreloc=subprocess.check_output(['aarch64-linux-gnu-readelf','-rW',t['path']],text=True)
 import re
 assert set(re.findall(r'R_AARCH64_\w+',reloc))<=set(re.findall(r'R_AARCH64_\w+',oldreloc)),name
 row=dict(member=name,path=selected,sha256=sha(selected),source_sha256=sha(source),reference_path=t['path'],reference_sha256=t['sha256'],reused_candidate_switch_object=changed,reference_preserved=not changed)
 if changed:
  assert sha(c['compile_receipt'])==c['compile_receipt_sha256'];row.update(compile_receipt=c['compile_receipt'],compile_receipt_sha256=c['compile_receipt_sha256']);replacements.append(row)
 rows.append(row)
assert len(replacements)==93
(O/'corpus.rsp').write_text('\n'.join(r['path'] for r in rows)+'\n')
# Preserve every non-delta input from the exact F3-AF Thor reference, including dispatch.
reference_inputs=[]
for r in m['retained_inputs']:
 assert sha(r['path'])==r['sha256'];reference_inputs.append(r)
selected_names={r['member'] for r in replacements};old_by_name={Path(r['path']).name:r for r in reference_inputs}
for r in replacements:assert old_by_name[r['member']]['sha256']==r['reference_sha256']
save('substitutions.json',dict(task='T2397',substitutions=replacements,reference_manifest=str(A/'thor-manifest.json'),reference_manifest_sha256=sha(A/'thor-manifest.json'),retained_inputs=[r for r in reference_inputs if Path(r['path']).name not in selected_names],reference_link_command=m['link_command'],reference_configuration=ref['generator']['configuration'],probes='E2 must rebase guest-PC probes after linking; original host PCs are not valid'))
save('delivery.json',dict(task='T2397',status='PASS_THOR_OBJECT_HANDOFF_NOT_LINKED_OR_RUN',objects=rows,object_count=466,reference_objects_preserved=373,reused_switch_candidate_objects=93,linux_probe_object_sha256=sha(out),linux_probe_receipt_sha256=sha(cr),generator_commit=cand['generator_commit'],certified_sites=199,baseline_cross_target_identical_objects=466,substitutions_sha256=sha(O/'substitutions.json'),corpus_rsp_sha256=sha(O/'corpus.rsp'),reference_manifest_sha256=sha(A/'thor-manifest.json'),candidate_manifest_sha256=sha(C/'delivery.json'),configuration=ref['generator']['configuration'],limits=['Only object preparation; E2 owns linking and rebasing probes','No Thor execution, NRO, complete candidate ISA/review or performance claim'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('PASS 93 reused candidate objects, 373 reference preserved, 1 Linux compatibility probe; no link/run')
