import json,hashlib,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');p=W/'build/noncorpus/config.json';c=json.loads(p.read_text());records=[]
for task,name in [('t3224/switch','r0v3_capture'),('t3228','t3187_frame'),('t3216','t3161_joint')]:
 rec=json.loads((R/'out'/task/(name+'.o.receipt.json')).read_text());root=Path('runtime/switch/source/selected/t3670')/name;files=[]
 for item in rec['sources']+rec['headers']:
  if item['origin']!='git':continue
  path=item['git_path'];rel=Path(path.removeprefix('runtime/switch/source/')) if path.startswith('runtime/switch/source/') else Path(path).name;dest=root/rel;data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',item['commit']+':'+path]);h=hashlib.sha256(data).hexdigest();assert h==item['git_blob_sha256']==item['sha256_after'];(W/dest).parent.mkdir(parents=True,exist_ok=True);(W/dest).write_bytes(data);c['pins'][dest.as_posix()]=h;files.append(dict(path=dest.as_posix(),sha256=h,upstream=path,commit=item['commit']))
 (W/root/'.gitattributes').write_text('* -text\n');row=next(r for r in c['sources'] if r['name']==name+'.o');row['source']=(root/rec['sources'][0]['git_path'].removeprefix('runtime/switch/source/')).as_posix();flags=c['profiles']['renderer']['flags_template'][:];clean=['-I{source}/'+root.as_posix()];i=0
 while i<len(flags):
  if flags[i]=='-include':i+=2;continue
  if flags[i].startswith(('-DR0V3_SOURCE_COMMIT=','-DT3367_BLACKBOX_GUARD=')):i+=1;continue
  clean.append(flags[i]);i+=1
 row['flags_template']=clean;row['extra_flags_template']=['-include','{source}/'+(root/'t8_guest_memory.h').as_posix()]+[f for f in rec['command'] if f.startswith('-DR0V3_SOURCE_COMMIT=')];records.append(dict(name=name,reference_receipt=str(R/'out'/task/(name+'.o.receipt.json')),files=files))
p.write_text(json.dumps(c,indent=2)+'\n');(W/'build/noncorpus/autonomy-consumers.json').write_text(json.dumps(records,indent=2)+'\n')

