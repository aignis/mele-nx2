"""Reject stale or mixed runtime replacements before E2 links an exact corpus."""
import hashlib,json,sys
from pathlib import Path
STAMP=b'ME1RUNTIME_B:HEAP1:SIX_CORE1:FAST_HLE0:ABI3'
def require(path,sha256=None):
 p=Path(path);data=p.read_bytes()
 if STAMP not in data:raise ValueError('missing corrected runtime recipe: '+str(p))
 if sha256 and hashlib.sha256(data).hexdigest()!=sha256:raise ValueError('runtime hash mismatch: '+str(p))
def check(delivery,directory=None):
 d=json.loads(Path(delivery).read_text())
 for row in d['runtime_replacements']:
  p=Path(directory)/row['name'] if directory else Path(row['object'])
  require(p,row['sha256'])
 return len(d['runtime_replacements'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('delivery');p.add_argument('--objects-dir');a=p.parse_args()
 try: print('RUNTIME_RECIPE_PASS',check(a.delivery,a.objects_dir))
 except (ValueError,OSError) as e:print(e,file=sys.stderr);sys.exit(1)
