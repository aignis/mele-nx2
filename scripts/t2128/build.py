import pathlib,json,subprocess,hashlib,os
os.environ.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64')
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2128-sparse';O.mkdir(exist_ok=True);rows=[]
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
receipt=json.loads((W/'metadata/tasks/T2126/receipt.json').read_text());obj=R/receipt['object']['path'];assert sha(obj)==receipt['object']['sha256']
for source in receipt['sources']:
 blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','0d1b3e56:'+source['path']]);assert hashlib.sha256(blob).hexdigest()==source['sha256'],source['path']
for inp in receipt['link_inputs']:assert sha(inp['path'])==inp['sha256'],inp['path']
def run(cmd,name):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=180);(O/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(name=name,command=[str(x) for x in cmd],rc=p.returncode));print(name,p.returncode,(p.stdout+p.stderr)[-1000:]);assert p.returncode==0
cmd=json.loads((W/'metadata/tasks/T2126/link-command.json').read_text());cmd=[x.replace('/mnt/v/masseffect/build/t2126',str(O)) for x in cmd];run(cmd,'link')
run(['/opt/devkitpro/tools/bin/nacptool','--create','ME1 Sparse Query','ME1','2128',O/'sparse-probe.nacp'],'nacp')
run(['/opt/devkitpro/tools/bin/elf2nro',O/'sparse-probe.elf',O/'sparse-probe.nro','--nacp='+str(O/'sparse-probe.nacp')],'nro')
run(['python3',W/'scripts/check_nro.py',O/'sparse-probe.elf',O/'sparse-probe.nro'],'check-nro')
run(['python3',W/'scripts/e2_audit_09_isa.py',O/'sparse-probe.elf',O/'isa.json'],'isa')
d=dict(task='T2128',commands=rows,object=receipt['object'],artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in O.iterdir() if p.suffix in ['.elf','.nro','.map']},qemu='MISSING: T2125 is native host simulation/syntax, not QEMU; no reusable QEMU result supplied',limits='No global PASS; QEMU gate missing; ISA script is a directed prohibited-opcode scan; no FTP; physical query untested')
(O/'result.json').write_text(json.dumps(d,indent=2)+'\n')
