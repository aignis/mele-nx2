"""Verify Linux composition and publish reproducible receipts, without device access."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2414-f4-thor'
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
r=read(O/'verification.json');m=read(O/'identity.json');assert r['replaced']==2 and len(r['conserved'])==511
assert {x['name'] for x in r['replacements']}=={'code_139.o','code_369.o'}
assert r['measured_ELF_preserved_sha256']==sha(R/'out/t2396-linux42/thor.elf')=='c485b7c97a7a70122e12cb8da15340d356316fb9b1f44013969ea03c680b9095'
for name,item in r['artifacts'].items():assert sha(O/name)==item['sha256']
for p,h in m['selected']['thor'].items():assert sha(win(p))==h
r['recipe_commit']=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
r['delta_vs_measured']=dict(code_369='15 worker PCs: 10 LDAPR reads and 5 STLR writes, F3 crossing behavior restored',code_139='one LDAPR read at guest PC 0x6dc1e0; LDADDAL/SWPAL unchanged',ring='T2390 unchanged',telemetry='No bridge telemetry incorporated',corpus_3_2='No T2388 or T2397 corpus substitutions')
r['space_free_bytes']={x:shutil.disk_usage(x+':/').free for x in ['C','V']}
r['receipt_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
(O/'verification.json').write_text(json.dumps(r,indent=2)+'\n')
M=W/'metadata/tasks/T2414';M.mkdir(parents=True,exist_ok=True)
for n in ['verification.json','replacement-recipe.json','probe-proof.json']:shutil.copy2(O/n,M/n)
print(json.dumps(r['artifacts']['thor.elf']));print('PASS 2 replacements, 511 preserved, original measured ELF intact')
