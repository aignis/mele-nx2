"""Preflight formal IME recipe against pinned unchanged Thor control/candidate; never starts an incompatible run."""
import json,hashlib,subprocess,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3389';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(c,p):return subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',c+':'+p]).decode()
def source(receipt):
 r=json.loads(receipt.read_text());x=r['sources'][0];s=blob(x['commit'],x['git_path']);assert hashlib.sha256(s.encode()).hexdigest()==x['git_blob_sha256'];return r,s
mainrec,main=source(R/'out/t2048-thor-f1/main.receipt.json');threadrec,threads=source(R/'out/t3359/base-thread-receipt.json');witness=blob(mainrec['sources'][0]['commit'],'scripts/t2039/witness.h')
formal=(W/'scripts/run_t1_baseline_qemu.py').read_text();assert 't+1' in formal and 'ME1_SAMPLE_MS="1000"'in formal;assert 'end-start>0.301'in main and 'if (getenv("ME1_SAMPLE_MS")) return 8;'in main
assert 'if(match || candidate)'in witness and '!strcmp(root,"BIOA_PRO00")'in witness and 'if(script)*script=0' in witness
assert '-DLIFT_NATIVE_2CORE'not in threadrec['command'] and 'native_enabled=native && native[0]'in threads
seeds=[]
for name in ['t1943-thor-console-load','t1966-thor-1g-continuation']:
 p=R/'out'/name/'seed';rows=[dict(path=x.relative_to(p).as_posix(),sha256=sha(x))for x in sorted(p.rglob('*'))if x.is_file()];seeds.append(dict(origin=str(p),files=rows))
rows=[]
for name in ['t2592-thor-01','t3359']:
 p=R/'out'/name/'thor.elf';m=json.loads((p.parent/'thor-manifest.json').read_text());assert sha(p)==m['binary']['sha256'];b=p.read_bytes();assert b'IME_NAME opened backend=internal'in b
 main_input=next(x for x in m['retained_inputs']if x['path'].endswith('/main-effective.o'));assert sha(main_input['path'])==main_input['sha256'];rows.append(dict(elf=str(p),sha256=sha(p),main=main_input,markers={s:b.count(s.encode())for s in ['IME_NAME opened backend=internal','IME_DIALOG','ME1_CROSS_PERIODIC','ME1_PAD_SCRIPT','HOST_SAMPLE']}))
assert rows[0]['main']==rows[1]['main']
result=dict(task='T3389',status='BLOCKED_FORMAL_IME_RECIPE_INCOMPATIBLE_WITH_LINKED_MAIN',executed=False,runtime_or_nro_modified=False,formal_recipe=dict(path='scripts/run_t1_baseline_qemu.py',sha256=sha(W/'scripts/run_t1_baseline_qemu.py'),entry='0x80',seed='fresh run directory; no savedata seed copied by this recipe',buttons='CROSS 0x4000, 1 second intervals',success='IME_NAME opened; require_ime=True excludes asset-only milestone'),continuation_seeds=seeds,binaries=rows,cooperative=dict(host_control_available=True,mechanism='ME1_NATIVE_THREADS=0; base compile flags do not force native',execution_this_task=False,not_physical_switch_coverage=True),blockers=['Both linked main-effective.o objects reject ME1_SAMPLE_MS and >301 ms intervals before guest entry; formal IME recipe has sampling and 1000 ms intervals.','Formal fresh-directory seed differs from the savedata preflight required by current main; no equivalent formal new-game seed/entry contract accredited.','Continuation witness clears ME1_PAD_SCRIPT on valid BIOA_PRO00; extending that timeout cannot provide further button input.','Old supervisor matches sceImeDialogInit/IME_DIALOG; use actual runtime IME_NAME opened marker, not import-name strings.'],required='An accepted formal IME entry/main compatible with both frozen ELF inputs, with seed and effective buttons accredited. Changing runtime/linked main exceeds this recipe-only task.',sources=dict(main=mainrec['sources'][0],threads=threadrec['sources'][0]),t3387_material='No T3387 commit or out/t3387 artifact found locally; findings above independently checked.')
(O/'preflight.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],'cooperative host route available; no incompatible run launched')
