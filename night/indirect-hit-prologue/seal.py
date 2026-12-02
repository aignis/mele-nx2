from pathlib import Path
import json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hit-prologue';P=R/'out/night-20261201/packed-cache-asm';Q=R/'out/night-20261201/quota-native';B=R/'out/night-20261201/indirect-counter'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=[Q/n for n in ['candidate.c','routes.c','software-flags.c','context.S','production-provider.json']]+[B/n for n in ['cache-fixture.S','routes-fixture.S']]+[P/'build_bank.py',R/'out/night-20261201/indirect-hash/dispatch_gen.o',Path('/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source/lift_threads.c')]+[O/n for n in ['build.py','boundary.py','stats-bank.py','boundary.c','boundary-fixture.S','boundary-candidate.S','candidate.S','guest_context_asm.h']]
j=json.loads((O/'bank-results.json').read_text());j['inputs']={str(p).replace(str(R)+'/', ''):sha(p) for p in files};(O/'bank-results.json').write_text(json.dumps(j,indent=2)+'\n')
r=json.loads((O/'compose-recipe.json').read_text());r['evidence']['bank-results.json']=sha(O/'bank-results.json');r['object_receipts_verified']=True
for mode in ['OFF','ON','STATS-OFF','STATS-ON','UNPACKED-OFF','UNPACKED-ON']:
 x=json.loads((O/(mode+'.receipt.json')).read_text());assert sha(O/(mode+'.o'))==x['object']['sha256'];assert x['sources'][0]['sha256_before']==sha(O/'candidate.S')==x['sources'][0]['git_blob_sha256']
(O/'compose-recipe.json').write_text(json.dumps(r,indent=2)+'\n');print('RECEIPTS_AND_DEPENDENCIES_VERIFIED')
