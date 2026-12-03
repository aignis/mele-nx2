"""Rebuild only observer C after a diagnostic refinement; preserve verified hook objects."""
from pathlib import Path
import sys,os,json,subprocess,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2406');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W));sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
 m=json.loads((O/'manifest.json').read_text());commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
 for r in m['rows']:
  assert sha(r['source'])==r['source_sha256'] and sha(r['object'])==r['object_sha256'] and sha(r['compile_receipt'])==r['compile_receipt_sha256']
 for r in m['retained_inputs']:assert sha(r['path'])==r['sha256']
 assert sha(m['baseline_elf']['path'])==m['baseline_elf']['sha256']
 w=m['witness'];rec,rc,out,err=compile_with_receipt(object_path=w['object'],receipt_path=str(O/'receipts/witness.json'),command=w['command'],source_repo=str(W),source_commit=commit,sources=[('scripts/t2406/witness.c',w['source'])]);assert rc==0,err
 w.update(sha256=sha(w['source']),object_sha256=sha(w['object']),compile_receipt_sha256=sha(O/'receipts/witness.json'))
 p=subprocess.run(m['link_command'],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
 m['binary'].update(sha256=sha(m['binary']['path']),bytes=Path(m['binary']['path']).stat().st_size);m['observer_commit']=commit
 assert sha(m['baseline_elf']['path'])==m['baseline_elf']['sha256'];(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('PASS observer refresh; hook objects and measurement ELF preserved')
if __name__=='__main__':main()
