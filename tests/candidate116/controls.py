"""Verify added image sources reproduce unchanged members of the sealed115 base."""
from pathlib import Path
import argparse,json,subprocess
from build import BASE,PREFIX,sha,EXPECTED
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);a=ap.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
 assert sha(BASE/'libshadps4_videocore_sw2.a')==EXPECTED
 rows=[]
 for r in json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text()):
  if r['member'] not in ['src__video_core__texture_cache__image.cpp.o','src__video_core__texture_cache__image_view.cpp.o']:continue
  c=r['original_command'].copy();m=r['member'];original=Path(c[c.index('-c')+1]);out=o/m
  c[c.index('-o')+1]=str(out);c[c.index('-MF')+1]=str(out)+'.d'
  with (o/(m+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
  base=subprocess.check_output([PREFIX+'ar','p',str(BASE/'libshadps4_videocore_sw2.a'),m])
  import hashlib
  assert sha(out)==hashlib.sha256(base).hexdigest(),m
  rows.append(dict(member=m,object_sha256=sha(out),source=str(original),source_sha256=sha(original),command=c))
  print('PASS exact115 original control',m,flush=True)
 (o/'receipt.json').write_text(json.dumps(dict(status='PASS',objects=rows),indent=2)+'\n')
if __name__=='__main__':main()
