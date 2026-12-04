"""Exercise the prelink gate on real old/new Switch objects; never claim a candidate PASS."""
from pathlib import Path
import json,subprocess,tempfile,shutil,hashlib
import check
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3177';B=Path('/tmp/me1-build/t3177');B.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
contract=json.loads((W/'scripts/t3177/headers.json').read_text());archive=R/'out/t2181-f2/libvideocore-f2.a';reference=R/'out/t3161-joint-build/backend.cpp.o';old=check.definitions(archive);assert {r['member']for r in old}=={'backend.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o','t8_diag_switches.cpp.o'};assert {r['bytes']for r in old}=={808};assert check.definitions(reference)[0]['bytes']==952
for path,h in contract['headers'].items():assert check.sha(W/path)==h,path
b=Path(tempfile.mkdtemp(prefix='probe-',dir=B));assert b.resolve().is_relative_to(B.resolve());selected=[]
for name in contract['mandatory_members']:
 p=b/name
 if name=='backend.cpp.o':shutil.copyfile(reference,p)
 elif 'liverpool' in name:shutil.copyfile(R/'out/t3147'/name,p)
 else:p.write_bytes(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),name]))
 selected.append(str(p))
probe=b/'mixed.a';subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(probe)]+selected,check=True)
manifests=[R/'out/t3161-joint-build/handoff.json',R/'out/t3147/receipt.json'];result=check.audit(probe,manifests,contract,reference);assert result['status']=='REBUILD_OR_RECEIPTS_REQUIRED';assert result['objects']['backend.cpp.o']['compatible'];assert not result['objects']['src__video_core__amdgpu__liverpool.cpp.o']['compatible'];assert any(e['member']=='t8_diag_switches.cpp.o'and e['reason']=='incompatible_Snapshots_storage'for e in result['errors']);assert any(e['member']=='src__video_core__texture_cache__texture_cache.cpp.o'and e['reason']=='incompatible_Snapshots_storage'for e in result['errors']);(O/'mixed-rejection.json').write_text(json.dumps(result,indent=2))
(O/'test.json').write_text(json.dumps(dict(status='PASS_GATE_TESTS',control_definitions=old,expected_snapshot_bytes=952,mixed_archive=str(probe),mixed_archive_sha256=check.sha(probe),case_results=['control old size=808 in backend/texture_cache/diag','new backend size=952 and generated header receipts accepted','new backend mixed with two old weak definitions rejected','E3 Liverpool old header receipts rejected','four mandatory consumers required; no missing-header shortcut'],final_candidate_pass=False),indent=2));print('PASS gate: exact old/new size census; good backend accepted; old texture/diag storage and Liverpool headers rejected')
