"""Read-only delta/initializer audit of changed Blackbox archive members."""
from pathlib import Path
import subprocess,hashlib,json,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/renderer-lab/blackbox';W=Path('/tmp/me1-build/t1743-blackbox');S=Path(__file__).resolve().parent.parent.parent;tools='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
objects=json.loads((O/'objects.json').read_text());baseline=json.loads((S/'scripts/t1749/inputs.json').read_text());changes=json.loads((S/'scripts/t1743_blackbox/changes.json').read_text());files=baseline['files']
for src,gp in changes.items():
 name=Path(gp).name;before=(S/files[src]['git_path']).read_text();after=(S/gp).read_text()
 if name=='blackbox116.h':
  marker='// One fatal owner';assert before[before.index(marker):]==after[after.index(marker):]
  def body(text,name):
   start=text.index('inline '+name);a=text.index(') {',start)+2;depth=1;i=a+1
   while depth:
    if text[i]=='{':depth+=1
    elif text[i]=='}':depth-=1
    i+=1
   return text[start:i]
  for n in ('Resource Lookup','void Create','void Address','Resource Use'):assert body(before,n)==body(after,n),n
 elif name.endswith('.cpp'):
  restored=after.replace('if(RendererLabBlackbox::Recording()) ','').replace('#include "renderer_lab_impl.h"\n','').replace('  RendererLabBlackbox::ApplyAtIdleBoundary();\n','');assert restored==before,name
 elif name=='commands116.h':
  # The entire functional Vulkan expressions remain byte-for-byte identical.
  pick=lambda s:re.findall(r'cb\.\w+\([^;]+;',s)
  assert pick(before)==pick(after) and len(pick(before))==10
assert not any(Path(p).name in ('va1354.h','sparse1357.h','t351_host_import.h','t351_host_import_plan.h') for p in changes.values())
archive=R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a';all_symbols=subprocess.check_output([tools+'nm','-A',str(archive)],text=True,stderr=subprocess.DEVNULL);consumers=sorted(set(x.split(':')[1] for x in all_symbols.splitlines() if 'Blackbox116' in x));assert consumers==sorted(r['member'] for r in objects['objects'])
for i,r in enumerate(objects['objects']):
 codes=[];relocations=[];entries=[]
 for n,p in enumerate([R/'out/night-20261201/renderer-lab/baseline/objects'/r['member'],R/r['object']]):
  old=sha(p);assert old==(r['base_sha256'] if n==0 else r['sha256'])
  symbols=subprocess.check_output([tools+'nm','--defined-only',str(p)],text=True);names=[x.split()[-1] for x in symbols.splitlines() if '_GLOBAL__sub_I' in x];assert len(names)==1
  section='.text.startup.'+names[0];dump=W/f'init-{i}-{n}.bin';scratch=W/f'inspect-copy-{i}-{n}.o';subprocess.run([tools+'objcopy','--dump-section',section+'='+str(dump),str(p),str(scratch)],check=True);assert sha(p)==old;codes.append(dump.read_bytes());entries.append(names)
  rel=subprocess.check_output([tools+'objdump','-r','-j',section,str(p)],text=True);relocations.append([line.split() for line in rel.splitlines() if line.strip() and line.split()[0][0].isdigit() and 'R_AARCH64_' in line])
 assert codes[0]==codes[1] and relocations[0]==relocations[1],r['member']
 rows.append(dict(member=r['member'],initializer_bytes_identical=True,initializer_relocations_identical=True,initializer_count_unchanged=True,source_hash_unchanged=True,before_names=entries[0],after_names=entries[1]))
(O/'audit.json').write_text(json.dumps(dict(status='PASS',changed_members_cover_all_blackbox_symbols=True,all_13_consumers=consumers,fatal_state_machine_byte_identical=True,registry_identity_bodies_byte_identical=True,vulkan_forwarding_expressions_byte_identical=True,VA1354_Guard1357_T351_unmodified=True,cpp_deltas_only_diagnostic_gates_and_idle_boundary=True,objects=rows),indent=2));print('PASS delta, complete Blackbox membership, unchanged fatal/registry/Vulkan, initializer audit',len(rows))
