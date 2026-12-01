import json,subprocess,hashlib,sys,time,os,datetime,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/128c-crash-ab';T=Path('/tmp/me1-build/t1681-ab');D=O/'retained-sources';D.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
if '--hold' in sys.argv:
 while not (O/'retention-release').exists():
  (O/'retention-heartbeat.json').write_text(json.dumps({'pid':os.getpid(),'utc':now(),'init_stat':Path('/proc/1/stat').read_text(),'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'release':'create out/128c-crash-ab/retention-release only AFTER BOTH NRO GATES finish'}))
  time.sleep(5)
 sys.exit(0)
receipts=[];entries={};restored=[];objects=[]
for v in ['A','B']:
 c=json.loads((O/('compose-'+v+'.json')).read_text())
 for obj in c['objects']:
  rp=R/obj['compile_receipt'].replace(chr(92),'/');assert sha(rp.read_bytes())==obj['receipt_sha256'];rc=json.loads(rp.read_text());receipts.append((v,obj,rp,rc))
  for e in rc['sources']+rc['headers']:
   assert e['origin']=='git';key=(e['repo'],e['commit'],e['git_path']);h=e['git_blob_sha256'];assert h==e['sha256_before']==e['sha256_after'];entries.setdefault(key,{'sha256':h,'locals':set()})['locals'].add(e['local_path'])
# Batch Git reads are actual blob bytes, never checkout-normalized.
procs={}
for (repo,commit,gp),e in entries.items():
 if repo not in procs:procs[repo]=subprocess.Popen(['git','-C',repo,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 p=procs[repo];p.stdin.write((commit+':'+gp+'\n').encode());p.stdin.flush();head=p.stdout.readline().decode().split();assert head[1]=='blob';b=p.stdout.read(int(head[2]));assert p.stdout.read(1)==b'\n';assert sha(b)==e['sha256']
 durable=D/e['sha256']
 if durable.exists():assert sha(durable.read_bytes())==e['sha256']
 else:durable.write_bytes(b)
 for lp in sorted(e['locals']):
  local=Path(lp)
  if local.is_relative_to(T):
   local.parent.mkdir(parents=True,exist_ok=True)
   if local.exists():assert sha(local.read_bytes())==e['sha256']
   else:local.write_bytes(b);restored.append(lp)
  assert local.is_file() and sha(local.read_bytes())==e['sha256'],lp
for p in procs.values():p.stdin.close();assert p.wait()==0
# Preserve original object paths too; selected objects are already durable, no compilation.
for v,obj,rp,rc in receipts:
 data=(R/obj['path'].replace(chr(92),'/')).read_bytes();assert sha(data)==rc['object']['sha256']==obj['sha256'];target=Path(rc['object']['path']);assert target.is_relative_to(T);target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():assert sha(target.read_bytes())==sha(data)
 else:target.write_bytes(data)
 objects.append({'receipt':str(rp.relative_to(R)),'selected_object':obj['path'],'sha256':sha(data)})
index=[{'repo':k[0],'commit':k[1],'git_path':k[2],'sha256':e['sha256'],'durable':str((D/e['sha256']).relative_to(R)),'local_paths':sorted(e['locals'])} for k,e in entries.items()]
(O/'retained-sources-index.json').write_text(json.dumps(index,indent=2))
# Run the real, unchanged provenance validator on all four selection manifests.
checks=[];gate=R/'out/source-object-provenance-gate/check_nro.py';prep=R/'out/128d-crash-ab-prepared'
for v,obj,rp,rc in receipts:
 n=Path(rc['object']['name']).name
 selection=O/(v+'-'+n+'-retention-selection.json')
 selected=R/obj['path'].replace(chr(92),'/')
 selection.write_text(json.dumps({'schema_version':'2.0','linked_objects':{n:{'path':str(selected),'selected_sha256':obj['sha256']}},'objects':{n:{'kind':'new','compile_receipt':str(rp)}}},indent=2))
 report=O/(v+'-'+n+'-retention-validation.json');cmd=[sys.executable,str(gate),'--provenance-manifest',str(selection),'--json-out',str(report)]
 result=subprocess.run(cmd,capture_output=True,text=True);(O/(v+'-'+n+'-retention-validation.log')).write_text(result.stdout+result.stderr)
 checks.append({'variant':v,'receipt':str(rp.relative_to(R)),'command':cmd,'exit':result.returncode,'result':'PASS' if result.returncode==0 else 'FAIL','report':str(report.relative_to(R))})
report={'task':'T1685 (retención fuentes A/B)','utc':now(),'status':'PASS' if all(c['exit']==0 for c in checks) else 'FAIL','restored_paths':restored,'blobs':len(index),'durable_index':'out/128c-crash-ab/retained-sources-index.json','checks':checks,'objects':objects,'no_compilation':True,'original_receipts_unchanged':True,'retention':'foreground WSL holder, release only after both NRO gates; durable blob copy remains','cause':'Repeated WSL userspace starts invoke systemd-tmpfiles-setup.service; active D /tmp rule removes contents on startup. See retention-system-evidence.json.'}
report.update({'verified_tmp_paths':sorted(set(lp for e in index for lp in e['local_paths'] if Path(lp).is_relative_to(T))),'durable_index_sha256':sha((O/'retained-sources-index.json').read_bytes()),'restorer':'out/128c-crash-ab/restore-sources.py','launcher':'out/128c-crash-ab/restore-sources.ps1','keeper':json.loads((O/'retention-heartbeat.json').read_text())})
(O/'source-retention.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':report['status'],'blobs':len(index),'restored':len(restored),'checks':[c['result'] for c in checks]}));sys.exit(0 if report['status']=='PASS' else 1)
