import pathlib,json,hashlib,subprocess,shlex,os,shutil
P=pathlib.Path;R=P('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t1980-f0';B=P('/tmp/me1-build/t1980');B.mkdir(parents=True,exist_ok=True);F=R.parent/'build/t1980';F.mkdir(parents=True,exist_ok=True);T='F0-base133-ME1'
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def read(p):return json.loads(P(p).read_text(encoding='utf-8-sig'))
def dump(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(c,n,cwd=B):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True)
units=read(R/'out/t1975-f0/final-unit-results.json')['units'];prior=read(R/'out/t1958-rebuild/replay-plan.json')['units'];by={(u['group'],u['unit']):u for u in prior};index=[]
for u in units:
 name=u.get('object',u.get('member'));g=u['group'];p=by[g,name];a=u['t1975']['artifact'] if 't1975' in u else p['artifact'];h=u['candidate_sha256'];assert sha(R/a)==h
 index.append(dict(group=g,unit=name,selected_artifact=a,selected_sha256=h,historical=dict(reference_sha256=p['reference_sha256'],t1958_artifact=p['artifact'])))
assert len(index)==253 and sum('t1975' in u for u in units)==41;dump('link-index.json',dict(source_commit='4626c2106b6a83c9a83fff48d82fbe3fdd224ed4',units=index))
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';archive=B/'libvideocore.a';assert not archive.exists()
original=R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a';order=subprocess.check_output([cc+'ar','t',str(original)],text=True).splitlines();render={u['unit']:u for u in index if u['group']=='renderer'};assert len(order)==len(render)==187
run([cc+'ar','rcs',str(archive)]+[str(R/render[n]['selected_artifact']) for n in order],'archive.log')
runtime={u['unit']:u for u in index if u['group']=='runtime'}
identity=read(R/'out/133-savedata-names-prepared/identity-effective.json')
for path,h in identity['corpus'].items():assert sha(path)==h
for path,h in identity['effective_archives'].items():assert sha(path)==h
for path,v in identity['configs'].items():assert sha(path)==v['sha256']
line=next(x for x in (O/'inherited-dryrun.log').read_text().splitlines() if x.startswith(cc+'g++ '));c=shlex.split(line);oldout=c[c.index('-o')+1];raw=F/(T+'.elf');c[c.index('-o')+1]=str(raw)
c=[str(R/runtime[x]['selected_artifact']) if x in runtime else str(archive) if x==str(original) else '-Wl,-Map,'+str(F/(T+'.map')) if x.startswith('-Wl,-Map,') else x for x in c]
env=read(R/'out/133-savedata-names-prepared/link-command.json')['env'];os.environ.update(env)
dump('link-command.json',dict(command=c,cwd=str(B),env=env));assert not raw.exists();run(c,'run-link.log')
elf=F/(T+'-nx2.elf');run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(raw),str(elf)],'patch-libgcc.log')
nro=F/(T+'.nro');nacp='/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp';run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(nro),'--nacp='+nacp],'elf2nro.log')
run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(elf)],'check_nro.log')
for p in [raw,elf,nro,F/(T+'.map')]:shutil.copy2(p,O/p.name)
artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in [raw,elf,nro,F/(T+'.map')]};dump('verification.json',dict(task='T1980',source_commit='4626c2106b6a83c9a83fff48d82fbe3fdd224ed4',link='PASS',check_nro='PASS',artifacts=artifacts,identical_nro133=sha(nro)=='bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe',FTP=False,review='PENDING',ISA='PENDING',Thor='PENDING Normandy',Auditor='PENDING valida la fase contra el plan'))
print('LINK CHECK_NRO PASS',artifacts[T+'.nro'],flush=True)
