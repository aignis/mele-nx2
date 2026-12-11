import pathlib,json,subprocess,hashlib,os
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2135-sparse';O.mkdir(exist_ok=True);M=W/'metadata/tasks/T2135';M.mkdir(parents=True,exist_ok=True)
os.environ.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
A=R/'out/t1417-unwinder-nosve/libgcc.a';assert sha(A)=='8c0b9ef883abc9db134c03b50573abf2d509edc93b325978717736dcc087f8d0'
obj=R/'out/t2126-sparse-object/main.o';assert sha(obj)=='6223d97104a79e7491c65fc859a9d96f4b9d5aabbb30a82c7289b1f11ac220df'
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=180);log=O/(name+'.log');log.write_bytes(p.stdout+p.stderr);rows.append(dict(command=list(map(str,cmd)),rc=p.returncode,output_sha256=sha(log)));print(name,p.returncode);assert p.returncode==0
cmd=json.loads((W/'metadata/tasks/T2126/link-command.json').read_text());cmd=[s.replace('/mnt/v/masseffect/build/t2126',str(O)) for s in cmd];cmd.insert(cmd.index('-lnx')+1,str(A));run(cmd,'link')
run(['/opt/devkitpro/tools/bin/nacptool','--create','ME1 Sparse Query','ME1','2128',O/'sparse-probe.nacp'],'nacp')
run(['/opt/devkitpro/tools/bin/elf2nro',O/'sparse-probe.elf',O/'sparse-probe.nro','--nacp='+str(O/'sparse-probe.nacp')],'nro')
run(['python3',W/'scripts/check_nro.py',O/'sparse-probe.elf',O/'sparse-probe.nro'],'check-nro')
run(['python3',W/'scripts/e2_audit_09_isa.py',O/'sparse-probe.elf',O/'isa.json'],'isa')
isa=json.loads((O/'isa.json').read_text());assert not isa['prohibited'] and not isa['observed_sme_sve']
mp=(O/'sparse-probe.map').read_text();witness=[s for s in mp.splitlines() if 'unwind-dw2.o' in s];assert witness and all(str(A) in s for s in witness);assert 'probe-unwind.o' not in mp
(O/'unwinder-map.txt').write_text('\n'.join(witness)+'\n')
d=dict(task='T2135',base='bf8967f9b8b563cbe0ed8460d8f798e6d90c1e9f',status='LINK_CHECK_NRO_DIRECTED_ISA_PASS',commands=rows,archive={'path':str(A.relative_to(R)),'sha256':sha(A),'member_sha256':hashlib.sha256(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(A),'unwind-dw2.o'])).hexdigest()},map_witness=witness,object_sha256=sha(obj),artifacts={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in O.iterdir() if p.suffix in ['.elf','.nro','.map']},isa=isa,qemu='BLOCKED T2133 GSV bootstrap missing; no execution of this revised candidate claimed',limits='Directed opcode scan only; no physical validation or global source/object provenance PASS. Inherited T2126 inputs retained; only explicit archive added after -lnx. No FTP.')
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(d,indent=2)+'\n')
for n in ['isa.json','unwinder-map.txt','check-nro.log']: (M/n).write_bytes((O/n).read_bytes())
