"""Fail closed on stale source, old make exclusions or effective linked objects."""
from pathlib import Path
import argparse,subprocess,tempfile,hashlib,json,shlex,re
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def normalized(path):
 with tempfile.TemporaryDirectory() as tmp:
  out=Path(tmp)/'object';subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy','--strip-debug',str(path),str(out)],check=True);return sha(out)
def main():
 p=argparse.ArgumentParser();p.add_argument('--package',required=True,type=Path);p.add_argument('--link-command',required=True,type=Path);p.add_argument('--producer',required=True,type=Path);p.add_argument('--runtime-dir',type=Path);p.add_argument('--map',type=Path);p.add_argument('--elf',type=Path);p.add_argument('--nro',type=Path);p.add_argument('--receipt',required=True,type=Path);a=p.parse_args()
 r=json.loads((a.package/'native-receipt.json').read_text());link=json.loads(a.link_command.read_text());command=link['command'];protected={'lift_perf.o','lift_overlay.o'}
 assert sha(a.package/'libshadps4_videocore_sw2.a')==r['archive_sha256']
 for token in command:
  if token.startswith('MAKE='):
   words=shlex.split(token[5:]);
   for i,w in enumerate(words):
    if w in ['-o','--old-file','--assume-old']:assert i+1<len(words) and Path(words[i+1]).name not in protected,'stale-object make exclusion'
    elif w.startswith(('-o','--old-file=','--assume-old=')):
     target=w[2:] if w.startswith('-o') else w.split('=',1)[1];assert Path(target).name not in protected,'stale-object make exclusion'
 lib=next(x.split('=',1)[1] for x in command if x.startswith('VIDEOCORE_LIB='));assert sha(lib)==r['archive_sha256']
 for obj in r['objects']:
  assert sha(a.package/obj['name'])==obj['object_sha256'];assert sha(obj['command'][0])==obj['compiler_sha256']
  for f,h in obj['dependencies'].items():assert sha(f)==h,('changed dependency',f)
 for rel,h in r['repo_sources'].items():assert sha(a.producer/rel)==h,('producer source mismatch',rel)
 result={'task':'T1350','phase':'pre-link','status':'PASS','package_archive_sha256':r['archive_sha256'],'link_command_sha256':sha(a.link_command),'source_match':True,'make_exclusions_checked':True}
 if a.runtime_dir or a.map or a.elf or a.nro:
  assert all([a.runtime_dir,a.map,a.elf,a.nro]),'post-link requires runtime-dir, map, elf and nro'
  target=next(x.split('=',1)[1] for x in command if x.startswith('GFX_TARGET='));assert a.runtime_dir.resolve()==(a.producer/'runtime/switch'/('build-'+target)).resolve(),'effective build directory mismatch'
  assert Path(link['cwd']).resolve()==(a.producer/'runtime/switch').resolve()
  text=a.map.read_text();effective={}
  for obj in r['objects']:
   if obj['name'] not in protected:continue
   f=a.runtime_dir/obj['name'];assert normalized(f)==obj['normalized_sha256'],('effective object differs',str(f));assert re.search(r'LOAD\s+(?:\S*/)?'+re.escape(obj['name'])+r'(?:\s|$)',text),obj['name'];effective[obj['name']]=sha(f)
  assert lib in text and 'backend.cpp.o' in text
  for symbol in ['lift_perf_status_format','lift_overlay_format_menu','lift_overlay_set_hud_budget']:assert re.search(r'0x[0-9a-f]+\s+'+symbol+r'\b',text),symbol
  result.update(phase='post-link',effective_runtime=effective,map_sha256=sha(a.map),elf_sha256=sha(a.elf),nro_sha256=sha(a.nro))
 a.receipt.write_text(json.dumps(result,indent=2)+'\n');print('PASS '+result['phase']+' source/compiler/object/archive provenance')
if __name__=='__main__':main()
