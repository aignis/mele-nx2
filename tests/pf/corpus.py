"""Generate a separate PF corpus, hashes and deletion audit; never writes the input."""
from pathlib import Path
import sys,hashlib,json,concurrent.futures
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from pf_dead import rewrite_pf
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def one(pair):
 src,dst=map(Path,pair);before=src.read_bytes();text=before.decode();new,audit=rewrite_pf(text)
 dst.write_text(new)
 twice,again=rewrite_pf(new);assert twice==new and not again,src.name
 removed={i-1 for a in audit for i in a['deleted_lines']}
 assert ''.join(l for i,l in enumerate(text.splitlines(keepends=True)) if i not in removed)==new
 return {'name':src.name,'input_sha256':hashlib.sha256(before).hexdigest(),'output_sha256':sha(dst),'input':str(src),'output':str(dst),'deletions':audit}
if __name__=='__main__':
 src,dst=map(Path,sys.argv[1:]);assert not dst.exists();dst.mkdir(parents=True)
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
  results=list(pool.map(one,[(str(p),str(dst/p.name)) for p in sorted(src.glob('*.s'))]))
 (dst.parent/'corpus-manifest.json').write_text(json.dumps(results,indent=2))
 print('corpus PASS',len(results),'removed',sum(len(r['deletions']) for r in results))
