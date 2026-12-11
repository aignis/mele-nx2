"""Fail closed until all three Snapshots consumers have new layout receipts."""
import argparse,hashlib,json,subprocess
from pathlib import Path
REQUIRED=('backend.cpp.o','texture_cache.cpp.o','t8_diag_switches.cpp.o')
def check(manifest,headers):
 rows={('texture_cache.cpp.o' if r['member']=='src__video_core__texture_cache__texture_cache.cpp.o' else r['member']):r for r in manifest['objects']};missing=set(REQUIRED)-set(rows)
 if missing:raise ValueError('Missing rebuilt Snapshots consumers: '+','.join(sorted(missing)))
 arc=manifest['archive'];archive=arc['archive'] if isinstance(arc,dict) else arc
 ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
 for name in REQUIRED:
  row=rows[name];raw=Path(row['path']).read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==row['sha256']
  rp=Path(row['receipt']);assert hashlib.sha256(rp.read_bytes()).hexdigest()==row['receipt_sha256'];rec=json.loads(rp.read_text());assert rec['compile_returncode']==0
  layout=[h for h in rec['headers'] if h.get('git_path') in headers];assert layout,name+' has no layout header'
  for h in layout:assert h['git_blob_sha256']==h['sha256_before']==h['sha256_after']==headers[h['git_path']],name+' uses old layout'
  assert subprocess.check_output([ar,'p',archive,row['member']])==raw,name+' is not selected in full archive'
 return dict(status='PASS_THREE_RECOMPILED_SNAPSHOT_CONSUMERS',members=list(REQUIRED),archive=archive)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);a=p.parse_args();print(json.dumps(check(json.loads(a.manifest.read_text()),json.loads(Path(__file__).with_name('layout-header-hashes.json').read_text())),indent=2))
