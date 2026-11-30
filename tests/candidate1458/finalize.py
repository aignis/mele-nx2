"""Finalize T1474 after package.py passes; no integration or NRO."""
from pathlib import Path
import hashlib,json,shutil,difflib,subprocess,sys
HERE=Path(__file__).parent;O=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');S=O/'source'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=(O/'reference/sw_libc_shims.c').read_text();candidate=(S/'sw_libc_shims.c').read_text()
assert sha(O/'reference/sw_libc_shims.c')=='6c600f8771b15f19cf4a46362247fa2bac73a924e9464c112a6b636d0025bd39'
reverted=candidate.replace('#include "hle_call.h"\n#include "lift_savedata.h"','#include "hle_call.h"').replace('\n    uint64_t savedata_result;\n    if(lift_savedata_hle(name,a,guest,GUEST_SIZE,&savedata_result))return savedata_result;','');assert reverted==base
expected=(O/'reference/psf.cpp').read_text()
for start,end in [('bool PSF::Open(const std::filesystem::path&','bool PSF::Open(const std::vector<u8>&'),('bool PSF::Encode(const std::filesystem::path&','std::vector<u8> PSF::Encode()')]:
 i=expected.index(start);j=expected.index(end,i);expected=expected[:i]+expected[j:]
expected=expected.replace('#include "common/assert.h"','#include "port_assert.h"').replace('#include "common/io_file.h"','').replace('#include "common/logging/log.h"','').replace('#include "core/file_format/psf.h"','#include "psf.h"');assert expected==(S/'psf_upstream/psf.cpp').read_text()
(O/'psf-port.patch').write_text(''.join(''.join(difflib.unified_diff((O/'reference'/n).read_text().splitlines(True),(S/'psf_upstream'/n).read_text().splitlines(True),fromfile='upstream/'+n,tofile='port/'+n)) for n in ['psf.cpp','psf.h']))
hook=''.join(difflib.unified_diff(base.splitlines(True),candidate.splitlines(True),fromfile='a/sw_libc_shims.c',tofile='b/sw_libc_shims.c'));(O/'shim-hook.patch').write_text(hook)
files=['lift_savedata.c','lift_savedata.h','lift_savedata_psf.cpp','lift_savedata_psf.h']+[p.relative_to(S).as_posix() for p in (S/'psf_upstream').rglob('*') if p.is_file()]
patch=hook
for n in files:patch+=''.join(difflib.unified_diff([], (S/n).read_text(encoding='utf-8-sig').splitlines(True),fromfile='/dev/null',tofile='b/'+n))
(O/'delta.patch').write_text(patch)
commands=json.loads((O/'switch-command.json').read_text());objects=[]
for c in commands:
 p=Path(c[c.index('-o')+1]);src=Path(c[c.index('-c')+1]);sections=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-SW',str(p)],text=True);assert '.gnu.lto_' not in sections
 objects.append(dict(object=p.name,sha256=sha(p),source=src.relative_to(O).as_posix(),source_sha256=sha(src),command=c))
prov=json.loads((O/'provenance.json').read_text())
limits=['Static T1464 kernel path; game execution and all saves not established','FIOS unhandled; ABI not established','Single mount /savedata0; fixed title CUSA19500','No cloud/backup/SaveDataMemory/full SaveData API or block quota enforcement','Search supports dirname order and params; other sort keys/infos return PARAMETER','Dialog needs explicit backend response; no UI wiring','SD and power-loss durability not physically tested']
receipt=dict(task='T1474 (guardado para 125)',previous_task='T1466 (icono y metadata)',scope='isolated 122 delta for E2 composition on 124; no integration performed',base_shims_sha256=sha(O/'reference/sw_libc_shims.c'),upstream_revision=prov['revision'],objects=objects,sources={p.relative_to(O).as_posix():sha(p) for p in S.rglob('*') if p.is_file()},static_guest_path='T1464 _fn_0x16416e0',limitations=limits)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
v=json.loads((O/'verification.json').read_text());v.update(task='T1474',status='PASS, kernel fixture scope',upstream_codec='memory codec unchanged; filesystem methods/includes adapted',copy_icon='create with flag 0x10, optional absent source, copy error fails mount, remount preserves SaveIcon',metadata='Get/Set, PSF persisted, independent fixture and vendor key preserved, dialog/search params',cycle='writer create -> list -> unmount; new process mount RDONLY -> read identical data/icon/PSF',failures='ENOSPC, fsync, corrupt PSF, invalid guest buffers, RO, icon source directory, busy, traversal/symlinks',limitations=limits);(O/'verification.json').write_text(json.dumps(v,indent=2))
(O/'recipe').mkdir(exist_ok=True)
for n in ['prepare.py','package.py','fixtures.py','finalize.py']:
 p=HERE/n
 if p.resolve()!=(O/'recipe'/n).resolve():shutil.copy2(p,O/'recipe'/n)
if (HERE/'RECIPE.txt').exists():shutil.copy2(HERE/'RECIPE.txt',O/'RECIPE.txt')
F=O/'fixtures';F.mkdir(exist_ok=True);sys.path.insert(0,str(HERE));from fixtures import encode,EXPECTED,PIXEL
(F/'independent-param.sfo').write_bytes(encode({'VENDOR_TOKEN':0xaabbccdd,**EXPECTED}));(F/'app0-save_data.png').write_bytes(PIXEL);(F/'expected.json').write_text(json.dumps({k:v.hex() if isinstance(v,bytes) else v for k,v in EXPECTED.items()},indent=2))
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.relative_to(O).as_posix()+'\n' for p in sorted(O.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
print('T1474 final',sha(O/'delta.patch'),len(objects),'AArch64 objects')
