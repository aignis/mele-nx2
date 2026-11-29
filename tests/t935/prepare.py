"""Compose T921 + T933 delivery without compilation or execution."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t935'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
OUT.mkdir(exist_ok=True)
delivery=Path('/home/icasula/e1-t933-game-root/out/t933/delivery')
receipt=delivery.parent/'receipt.json';rec=json.loads(receipt.read_text());assert rec['status']=='PASS' and rec['commit'].startswith('da83f007')
d=json.loads((delivery/'delivery.json').read_text());basepath=ROOT/'out/t921/build.json';b=json.loads(basepath.read_text());db=json.loads((delivery/'build.json').read_text())
assert b['t84_mode']=='passive' and b['corpus_count']==466
original={Path(x['path']).name:x for x in b['objects']};new={Path(x['path']).name:x for x in db['objects'] if Path(x['path']).name!='open_probe.o'}
changed={k for k in original if original[k]['sha256']!=new[k]['sha256']}
assert changed=={'sw_libc_shims.o','lift_hle_platform.o'} and set(original)==set(new)
assert {Path(x['path']).name for x in d['objects']}==changed
for x in d['objects']:assert sha(x['path'])==x['sha256']==new[Path(x['path']).name]['sha256']
# Unchanged objects are trusted from T933 receipt; no repeat hashing of the corpus.
b.update(binary=d['unwrapped_binary'],binary_sha256=d['unwrapped_sha256'],objects=[new[k] for k in original],t933_root='/data/local/tmp/me1-bank/game')
assert sha(b['binary'])==b['binary_sha256'];assert sha(b['image'])==b['image_sha256'];assert Path(b['image']).stat().st_size==41426944
headers=subprocess.check_output(['readelf','-h',b['binary']],text=True);segments=subprocess.check_output(['readelf','-l',b['binary']],text=True);dynamic=subprocess.check_output(['readelf','-d',b['binary']],text=True)
assert 'AArch64' in headers and 'INTERP' not in segments and '(NEEDED)' not in dynamic
(OUT/'dependencies.txt').write_text(headers+segments+dynamic)
save(OUT/'build.json',b)
c=json.loads((ROOT/'tests/thor/thor.example.json').read_text());c.update(build=str(OUT/'build.json'),env={'ME1_GAME_ROOT':b['t933_root']},remote_binary='/data/local/tmp/me1-bank/lift-host-t935');save(OUT/'thor.json',c)
save(OUT/'receipt.json',dict(status='PREPARED_OFFLINE',base='T921/72 885e9288',change='da83f007',automation='3b1da331 with Windows ADB path adapter',binary=b['binary'],binary_sha256=b['binary_sha256'],image=b['image'],image_sha256=b['image_sha256'],verified_objects=d['objects'],trusted_unchanged_objects=len(original)-2,parent_receipt=str(receipt),parent_receipt_sha256=sha(receipt),delivery_sha256=sha(delivery/'delivery.json'),static_aarch64=True,physical_execution=False,game_root=c['env']['ME1_GAME_ROOT'],dump_transfer=False,pending=['device preflight','startup gates','30?150','equivalence']))
print('READY',b['binary_sha256'])
