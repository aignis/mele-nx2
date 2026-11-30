from pathlib import Path
import subprocess,json,hashlib,shutil
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/126-real-profile-load';R=O/'evidence';R.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bank=Path('/home/icasula/e1-t1309-vulkan/out/t1309/renderer721');receipt=json.loads((bank/'link-receipt.json').read_text());binary=bank/'lift-host';assert sha(binary)==receipt['binary_sha256']
# Inventory only: do not launch the historical full-game bank.
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g','--defined-only',str(binary)]
nm=subprocess.check_output(cmd,text=True);symbols={line.split()[-1] for line in nm.splitlines() if line.split()};providers=sorted(n for n in symbols if n.startswith('lift_savedata_'));assert not providers
host=Path('/home/icasula/e1-t590-native-inputs/out/t285/runtime-source/runtime/host');shim=Path('/home/icasula/e1-t590-native-inputs/out/t285/host/sw_libc_shims.c');s=shim.read_text();i=s.index('if (str_eq(name, "sceSaveDataDirNameSearch"))');search=s[i:s.index('return 0;',i)+9];assert 'for (int i = 0; i < 56; i++) r[i] = 0;' in search
main=(host/'main.c').read_text();i=main.index('e = getenv("ME1_ENTRY");');entry=main[i:main.index('return 0;',main.index('HOST_BLOCK_DONE',i))+9];assert '!strcmp(e, "0x80")' in entry and '_fn_0xb3ded0' in entry
(R/'bank-source-excerpts.txt').write_text('OBSERVED HISTORICAL SOURCE, not a reconstruction of linked machine code.\n'+str(shim)+' SHA256 '+sha(shim)+'\n'+search+'\n'+str(host/'main.c')+' SHA256 '+sha(host/'main.c')+'\n'+entry+'\n')
cmdlink=json.loads((bank/'link-command.json').read_text());assert not any('lift_savedata' in str(x) for x in cmdlink)
shutil.copy2(bank/'link-receipt.json',R/'historical-bank-link-receipt.json')
shutil.copy2(P/'out/pc-bank-inventory/inventory.txt',R/'historical-inventory.txt')
# Preserve metadata collection receipt and verify it against the actual source files.
SRC=P/'out/run125-analysis/savedata-snapshot';manifest=SRC/'manifest.sha256.json';before=sha(manifest);m=json.loads(manifest.read_text());assert m['complete'] and m['file_count']==3
for f in m['files']:
 local=SRC/Path(f['remote']).relative_to('/me1/savedata');assert f['complete'] and f['verified'] and local.stat().st_size==f['bytes'] and sha(local)==f['sha256']
shutil.copy2(manifest,R/'collection-manifest.json');assert sha(manifest)==before
result=json.loads((O/'result.json').read_text());result['resume_game']='NOT DEMONSTRATED: no resumable world state identified in the supplied profile; no game deserialization or load-menu execution';result['historical_bank_limit']=dict(binary=str(binary),sha256=sha(binary),provider_exported_symbols=providers,search_source='zeroes complete SearchResult and returns success; exact source excerpt retained',entry_source='ME1_ENTRY only selects 0x80 startup; otherwise 0xb3ded0; no profile-reader invocation contract',link_command_sha256=sha(bank/'link-command.json'),bank_not_run=True,proof_scope='binary identity and exported symbols verified; observed source excerpts are not claimed instruction-level binding')
result['gap']=dict(io='closed for the supplied real snapshot',deserializer='No identified callable game profile deserializer + initialized UE3 archive/object context in the directed bank. It links only provider, upstream PSF and load.c; no game corpus.',full_bank='Historical bank must bind the savedata provider before the real game can discover the profile; currently has no exported provider. Recovering/relinking the full bank was excluded.',resumable_save='Only M1.GamerProfile and its metadata/icon were supplied. No resumable career/level state was identified or loaded. Such state must be identified/provided and accepted by actual game execution before claiming menu visibility or resume.')
(O/'result.json').write_text(json.dumps(result,indent=2))
for n in ['load.c','run.py','evidence.py','RECIPE.txt']:
 dest=O/'recipe'/n
 if (H/n).resolve()!=dest.resolve():shutil.copy2(H/n,dest)
if H/'RECIPE.txt'!=O/'RECIPE.txt':shutil.copy2(H/'RECIPE.txt',O/'RECIPE.txt')
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS');(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.relative_to(O).as_posix()+'\n' for p in files))
print('PASS evidence:',len(files),'hashes; real collection receipt verified; bank identity verified; exact directed-bank boundary recorded')
