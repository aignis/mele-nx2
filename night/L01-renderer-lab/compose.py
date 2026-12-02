from pathlib import Path
import hashlib,json,subprocess,shutil,os,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/L01-renderer-lab';E=R/'out/night-20261201/renderer-lab/blackbox';P=R/'out/133-savedata-names-prepared';T=Path('/tmp/me1-build/t1772-link');B=Path('/mnt/v/masseffect/build/t1772-L01');T.mkdir(exist_ok=True,parents=True);B.mkdir(exist_ok=True,parents=True)
os.environ['DEVKITPRO']='/opt/devkitpro'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def item(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def put(n,v):(O/n).write_text(json.dumps(v,indent=2))
def run(c,cwd=None,log=None):
 if log:
  with (O/log).open('w') as f:subprocess.run(c,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True)
 else:subprocess.run(c,cwd=cwd,check=True)
assert shutil.disk_usage('/mnt/v').free>40*1024**3
m=json.loads((R/'out/139-no-stack-dmb/base-133-manifest.json').read_text());rec=json.loads((E/'compose-recipe.json').read_text());assert rec['ready'] and rec['abi']['eligible_options']==2 and rec['abi']['snapshot_bytes']==104
inputs=[]
for x in m['corpus_objects_466']+m['runtime_objects_66']:
 p=Path(x['path']);assert sha(p)==x['sha256'],str(p);inputs.append(item(p))
for path,h in m['effective_archives_14'].items():assert sha(Path(path))==h;inputs.append(item(Path(path)))
put('frozen-inputs.json',inputs)
for x in m['runtime_objects_66']:shutil.copy2(x['path'],T/x['name'])
shutil.copy2(O/'overlay/lift_overlay.o',T/'lift_overlay.o')
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=Path(rec['reference_archive']);lib=R/lib;assert sha(lib)==rec['reference_archive_sha256'];new=T/lib.name;shutil.copy2(lib,new)
changed=[]
for x in rec['objects']:
 p=R/x['object'];assert sha(p)==x['sha256'];assert sha(R/x['receipt'])==x['receipt_sha256'];before=subprocess.check_output([ar,'p',str(lib),x['member']]);assert hashlib.sha256(before).hexdigest()==x['base_sha256'];shutil.copy2(p,T/x['member']);changed.append(x)
run([ar,'r',str(new)]+[str(T/x['member']) for x in rec['objects']]);before=subprocess.check_output([ar,'t',str(lib)]).splitlines();after=subprocess.check_output([ar,'t',str(new)]).splitlines();assert before==after
members=[]
for n in before:
 name=n.decode();a=subprocess.check_output([ar,'p',str(lib),name]);b=subprocess.check_output([ar,'p',str(new),name]);ha=hashlib.sha256(a).hexdigest();hb=hashlib.sha256(b).hexdigest()
 if name not in {x['member'] for x in rec['objects']}:assert ha==hb,name
 members.append(dict(member=name,before=ha,after=hb))
put('archive-members.json',members);put('selected-objects.json',dict(renderer=changed,overlay=item(T/'lift_overlay.o'),overlay_receipt=item(O/'overlay/lift_overlay.o.receipt.json'),helper='renderer_overlay.c included in existing lift_overlay.o; no added LOAD'))
corpus=T/'corpus.rsp';corpus.write_text('\n'.join(x['path'] for x in m['corpus_objects_466'])+'\n');spec=m['exact_link_template'];target='L01-renderer-lab-ME1';raw=B/(target+'.elf');mp=B/(target+'.map')
# Corrected 133 effective wrappers, carried by accepted 139 link command.
l=json.loads((R/'out/139-no-stack-dmb/link-inputs/link-command.json').read_text())
cmd=[]
for x in l['command']:
 if x.startswith('@'):x='@'+str(corpus)
 elif x.startswith('-Wl,-Map,'):x='-Wl,-Map,'+str(mp)
 elif x==l['command'][-1]:x=str(raw)
 elif x==str(lib):x=str(new)
 cmd.append(x)
put('link-command.json',dict(cwd=str(T),command=cmd));run(cmd,T,'link.log')
loads=[x.strip() for x in mp.read_text(errors='replace').splitlines() if x.startswith('LOAD ')]
expected=m['load_lines_554'];norm=lambda s:s.replace(str(new),str(lib));assert [norm(x) for x in loads]==expected,(len(loads),len(expected));put('load-order-comparison.json',dict(status='PASS',count=554,normalization={str(new):str(lib)},base_133_manifest=item(R/'out/139-no-stack-dmb/base-133-manifest.json')))
final=B/(target+'-nx2.elf');nacp=B/(target+'.nacp');nro=B/(target+'.nro')
run(['python3',str(R/'scripts/patch_replay_libgcc.py'),str(raw),str(final)])
parent_nacp=R/'out/night-20261201/N02-indirect-counter/N02-indirect-counter-ME1.nacp';shutil.copy2(parent_nacp,nacp)
run(['/opt/devkitpro/tools/bin/elf2nro',str(final),str(nro),'--nacp='+str(nacp)])
run(['python3',str(R/'scripts/check_nro.py'),str(nro),str(final)],log='check_nro.log')
art={}
for k,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',mp),('nacp',nacp)]:
 dst=O/p.name;shutil.copy2(p,dst);art[k]=item(dst);art[k]['path']=str(dst.relative_to(R))
put('artifacts.json',art);print('LINK_CHECK_NRO_PASS',art['nro'])
