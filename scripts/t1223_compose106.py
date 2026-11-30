"""T1223 (composicion LTO runtime): exact84 payload with approved 45d8181c runtime."""
from pathlib import Path
import subprocess,json,hashlib,shutil,os,shlex
R=Path(__file__).resolve().parents[1];O=R/'out/t1223-compose106';B=Path('/home/icasula/e2-t1008-nro84');P=Path('/home/icasula/e2-t1223-lto/out/t1223-unified');N='106-lto-runtime-ME1';D=R/'runtime/switch'/('build-'+N);BD=B/'runtime/switch/build-84-object-wakes-ME1';T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(c,p,cwd=R,env=None):
 with p.open('w') as f:subprocess.run(list(map(str,c)),cwd=cwd,env=env,stdout=f,stderr=f,check=True)
def symbols(p):
 z=subprocess.check_output([T+'nm','-g','--defined-only',str(p)],text=True)
 return {l.split()[-1] for l in z.splitlines() if len(l.split())>=3}
def main():
 subprocess.run(['git','merge-base','--is-ancestor','f7b799af0e1f13a36a7f052b207fb3b2cca58dfa','HEAD'],cwd=R,check=True)
 O.mkdir(parents=True,exist_ok=True)
 assert not (R/'runtime/switch'/(N+'.elf')).exists(), 'Refuse to overwrite linked candidate'
 D.mkdir(parents=True,exist_ok=True)
 for f in BD.iterdir():
  if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
 for name in ['lift-gen','pd3-gen','codex-imports']:
  link=R/'out'/name
  if not link.exists():link.symlink_to(B/'out'/name,target_is_directory=True)
 package=Path('/mnt/v/masseffect/me1-sw2/out/t1223-import-slots');assert json.loads((package/'receipt.json').read_text())['commit'].startswith('45d8181c')
 run(['sha256sum','-c','SHA256SUMS'],O/'package-check.log',package)
 expected=json.loads((B/'out/t1008/objects.json').read_text())['candidate'];assert {p.name:sha(p) for p in D.glob('*.o')}==expected
 receipt=json.loads((P/'lto-receipt.json').read_text());inputs=json.loads((P/'inputs.json').read_text());assert len(receipt['objects'])==50
 replaced={}
 for row in receipt['objects']:
  name=row['name'];src=P/'lto'/name;assert sha(src)==row['output_sha256'];assert expected[name]==row['original_sha256'];shutil.copy2(src,D/name);replaced[name]=sha(src)
 for name in inputs['unchanged_assembly']:assert sha(D/name)==expected[name]
 base_symbols=symbols(BD/'84-object-wakes-ME1-nx2.elf');roots=sorted(set.union(*(symbols(BD/n) for n in replaced)) & base_symbols)
 (O/'roots.rsp').write_text('\n'.join('-Wl,--undefined='+s for s in roots)+'\n');write(O/'roots.json',dict(policy='Preserve externally visible runtime/HLE definitions retained in exact84, including assembly and runtime entry roots',symbols=roots))
 for n in ['patch_replay_libgcc.py']:
  shutil.copy2(B/'scripts'/n,R/'scripts'/n)
 m=R/'runtime/switch/Makefile.runtime-lift';text=(B/'runtime/switch/Makefile.runtime-lift').read_text();text=text.replace('-g $(ARCH) -Wl,-Map,','-g $(ARCH) $(T1223_LTO_FLAGS) -Wl,-Map,');m.write_text(text);(O/'effective-link.Makefile').write_text(text)
 prior=json.loads((B/'out/t1008/link-command.json').read_text());cmd=[x.replace('84-object-wakes-ME1',N) for x in prior['command']];cmd+=['T1223_LTO_FLAGS=-O2 -ffunction-sections -flto -Werror=lto-type-mismatch @'+str(O/'roots.rsp')]
 env=os.environ|prior['env'];write(O/'recipe.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch'),integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',declaration_fix=dict(commit='45d8181cda470162e31b433e4c2553dae8706fb6',receipt_sha256=sha(package/'receipt.json'),unification=json.loads((package/'unification.json').read_text())),lto=dict(objects=replaced,compile_delta=['-flto'],link_flags=['-O2','-ffunction-sections','-flto','-Werror=lto-type-mismatch'],roots=roots),original_assembly=inputs['unchanged_assembly'],original_runtime=expected,graphics='Original exact84 archive; no E3 LTO',clean_link=True))
 assert not (R/'runtime/switch'/(N+'.elf')).exists()
 run(cmd,O/'run-link.log',R/'runtime/switch',env)
 actual={p.name:sha(p) for p in D.glob('*.o')};assert actual==expected|replaced
 write(O/'objects.json',dict(base84=expected,candidate=actual,replaced=sorted(replaced)))
 print('CLEAN LINK PASS',flush=True)
if __name__=='__main__':main()
