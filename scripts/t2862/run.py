import json,hashlib,subprocess,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2862';O.mkdir(exist_ok=True)
W=Path('/home/icasula/me1-build/t2862');W.mkdir(parents=True,exist_ok=True)
fixture=Path(__file__).with_name('runtime-fixture.c');(O/'runtime-fixture.c').write_bytes(fixture.read_bytes())
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt={'task':'T2862','previous':'96fe96e19258d70d889ea980921f88c56f159623','candidate':'3c7591a511e1ebcc94fed7a7be972afbf1586d0f','fixture_sha256':h(fixture),'changes':['map 4096 MiB','wcsncpy source edge 0xffffffff'],'selector':'LIFT_HLE_INDEX133 undefined; on/off are same dispatch route; compare separate normal/LTO binaries','runs':{}}
for i,name in enumerate(['control','candidate']):
 old=json.loads((R/('out/t2856/control.json' if name=='control' else 'out/t2856/receipt.json')).read_text())
 cmd=old['command'] if name=='control' else old['commands'][0]
 cmd=[str(O/'runtime-fixture.c') if x.endswith('/t2856/runtime-fixture.c') else x for x in cmd]
 cmd[1:1]=['-g'];cmd[-1]=str(W/name)
 inputs={x:h(x) for x in cmd if x.endswith('.o')}
 build=subprocess.run(cmd,capture_output=True);(O/(name+'-build.log')).write_bytes(build.stdout+build.stderr)
 run={'build_command':cmd,'build_rc':build.returncode,'inputs':inputs};receipt['runs'][name]=run
 if build.returncode:continue
 binary=O/(name+'.elf');binary.write_bytes((W/name).read_bytes());run['elf_sha256']=h(binary)
 port=12862+i
 qcmd=['qemu-aarch64-static','-cpu','max','-g',str(port),str(binary)]
 with (O/(name+'-qemu.log')).open('wb') as log:
  q=subprocess.Popen(qcmd,stdout=log,stderr=log);time.sleep(1)
  gc=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q','-batch',str(binary),'-ex','set pagination off','-ex',f'target remote :{port}','-ex','continue','-ex','info registers pc','-ex','p $_siginfo','-ex','x/8i $pc-16','-ex','thread apply all bt']
  try:
   g=subprocess.run(gc,capture_output=True,timeout=100);(O/(name+'-gdb.log')).write_bytes(g.stdout+g.stderr);run['gdb_rc']=g.returncode
   run['qemu_rc']=q.wait(timeout=10)
  except subprocess.TimeoutExpired:
   q.kill();q.wait();run['timeout']=True
 run['qemu_command']=qcmd;run['gdb_command']=gc
 run['inputs_unchanged']=all(h(x)==v for x,v in inputs.items())
 (O/'receipt.json').write_text(json.dumps(receipt,indent=2))
a=(O/'control-qemu.log').read_bytes();b=(O/'candidate-qemu.log').read_bytes()
receipt['comparison']={'stdout_equal':a==b,'normal_exit':receipt['runs']['control'].get('qemu_rc'),'candidate_exit':receipt['runs']['candidate'].get('qemu_rc'),'both_contracts_pass':all(x in a and x in b for x in [b'PASS paired 27200 contracts',b'PASS cache collision',b'PASS real heap'])}
receipt['evidence_sha256']={p.name:h(p) for p in O.iterdir() if p.is_file() and p.name!='receipt.json'}
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt['comparison']))
