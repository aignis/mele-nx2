"""Read-only Xbox 360 executable identity gate for the existing me-nx recipe.

No game bytes are extracted or written. Only identity metadata is emitted.
"""
from pathlib import Path
import argparse,hashlib,json,os,struct,subprocess,types
PIN='650e14ef109fb0d39bd68ba8d7af61fe459265b8'
REV1='db14a72a5a24a57309b8c51bd0311c676b7018ca6524e3eb85fbc891c2dfc70b'
RUS={'20c619de3c31f5c4448e7c54062577df839d59b2eb5ac5c633a2953dbbe525a3','4beb582540010b25032e3a51e4ce84a6fb1a9f381adddd8b2def0dc5d6bf715d'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iso',type=Path,required=True);p.add_argument('--upstream',default='/home/icasula/investigador-masseffect-nx');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 git=(['wsl','-d','Ubuntu','--'] if os.name=='nt' else [])+['git','-C',a.upstream]
 def blob(path):return subprocess.check_output(git+['show',PIN+':'+path])
 source=blob('tools/extract_iso.py');docs=blob('docs/editions.md');assert REV1.encode() in docs and all(h.encode() in docs for h in RUS)
 m=types.ModuleType('extract_iso');m.__file__='tools/extract_iso.py';exec(compile(source,m.__file__,'exec'),m.__dict__)
 before=a.iso.stat()
 with a.iso.open('rb') as f:
  base,layout=m.find_partition(f);sector,size=m.read_volume_descriptor(f,base);entries=list(m.walk(f,base,sector,size));rel,e=next((rel,e) for rel,e in entries if rel.lower()=='default.xex');f.seek(base+e['sector']*2048);x=f.read(e['size'])
 after=a.iso.stat();assert before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns
 assert len(x)==e['size'] and x[:4]==b'XEX2'
 opt=dict(struct.unpack_from('>II',x,0x18+8*i) for i in range(struct.unpack_from('>I',x,0x14)[0]));media,ver,bver,title=struct.unpack_from('>4I',x,opt[0x40006]);security=struct.unpack_from('>I',x,0x10)[0];digest=hashlib.sha256(x).hexdigest();match=digest==REV1 and title==0x4D5307E8
 r=dict(task='T3004',iso=str(a.iso),iso_bytes=before.st_size,iso_read_only=True,iso_stat_unchanged=True,layout=layout,partition_base=base,directory_entries=len(entries),xex_sector=e['sector'],xex_bytes=len(x),xex_sha256=digest,title_id=f'{title:08X}',media_id=f'{media:08X}',version=f'{ver>>28}.{(ver>>16)&0xfff}.{(ver>>8)&255}.{ver&255}',base_version=f'{bver:08X}',image_base=f'{opt[0x10201]:08X}',entry_point=f'{opt[0x10100]:08X}',image_size=struct.unpack_from('>I',x,security+4)[0],upstream_repository=a.upstream,upstream_commit=PIN,source_hashes={path:hashlib.sha256(blob(path)).hexdigest() for path in ['tools/extract_iso.py','docs/editions.md','tools/build_host.sh','tools/codegen.sh','app/masseffect_manifest.toml']},expected_rev1_sha256=REV1,rev1_match=match,identified_edition='Mass Effect (Russia) (Ru)' if digest in RUS else 'Mass Effect (USA, Europe) (En,Es,Pl) (Rev 1)' if match else 'unknown',status='SUPPORTED_RUSSIAN_EDITION_IDENTIFIED' if digest in RUS else 'REV1_IDENTITY_MATCH' if match else 'UNSUPPORTED_IDENTITY',prepared_recipe=['python3 tools/extract_iso.py ISO --xex-only --output PERSISTENT_GAME_ROOT','tools/build_host.sh','EDITION_XEX=PERSISTENT_GAME_ROOT/default.xex tools/edition.sh ru codegen' if digest in RUS else 'tools/codegen.sh'],game_content_written=False,thor_used=False,limits=['Identity is based on default.xex and XEX header, not a full-disc hash or package integrity scan.','Russian hashes have an existing edition.sh ru recipe; direct English codegen is not valid for them.'])
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
