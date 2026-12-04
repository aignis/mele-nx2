"""Build and verify real prelink archive; final runtime/HUD delivery remains gated."""
import hashlib,json,subprocess,shutil,importlib.util
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3207';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ('/mnt/c','/mnt/v','/tmp'):assert shutil.disk_usage(p).free>40*1024**3
pre=json.loads((R/'out/t3203/prelink.json').read_text());rows=[r['selected'] for r in pre['snapshots']];assert len(rows)==len({r['member'] for r in rows})==10
identity=json.loads((R/'out/t2643/identity.json').read_text())['selected']['switch'];base=next(p for p in identity if Path(p).name=='libvideocore-f2.a');assert sha(base)==identity[base]
for row in rows:assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
selected=json.loads((R/'out/t3206/receipt.json').read_text());assert selected['result']=='PASS_INPUT_PARITY' and all(c['match'] for c in selected['checks']);writer=selected['selected_object'];assert sha(writer['path'])==writer['sha256'];recpath=R/selected['compile_receipt'];rec=json.loads(recpath.read_text());assert rec['object']['sha256']==writer['sha256']
writer_row=dict(member='t3161_joint.o',path=writer['path'],sha256=writer['sha256'],receipt=str(recpath),receipt_sha256=sha(recpath))
(O/'selected.json').write_text(json.dumps(dict(task='T3207',objects=rows+[writer_row]),indent=2)+'\n')
s=importlib.util.spec_from_file_location('gate',W/'scripts/t3177/check.py');gate=importlib.util.module_from_spec(s);s.loader.exec_module(gate)
archive=O/'libvideocore-t3158-prelink.a';assert not archive.exists(),'use new explicit output for a repeated composition';shutil.copy2(base,archive);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),*[r['path'] for r in rows]],check=True)
before=gate.archive_hashes(base);after=gate.archive_hashes(archive);assert set(before)==set(after)
required={r['member']:r['sha256'] for r in rows}
for name,h in after.items():assert h==required.get(name,before[name]),name
names=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','t',str(archive)],text=True).splitlines();assert all(names.count(r['member'])==1 for r in rows)
contract=json.loads((W/'scripts/t3177/headers.json').read_text());r=gate.audit(archive,[O/'selected.json'],contract,R/'out/t3161-joint-build/backend.cpp.o');(O/'snapshots-check.json').write_text(json.dumps(r,indent=2)+'\n');assert r['status']=='PASS_SNAPSHOTS_COMPATIBILITY',r['errors']
report=dict(task='T3207',status='PASS_REAL_ARCHIVE_TEN_UNIQUE_HASHED_CANONICAL_CONSUMERS',archive=str(archive),archive_sha256=sha(archive),base_archive=base,base_sha256=sha(base),selected=rows,writer=writer_row,unique_selected_members=10,all_other_members_unchanged=True,checker=str(O/'snapshots-check.json'),checker_sha256=sha(O/'snapshots-check.json'),link_status='WAIT_T3192_AND_FINAL_E3_HUD',ELF=None,map=None,NRO=None,check_nro='NOT_RUN')
(O/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(r['status'],'ten unique members; all hashes match; unchanged inherited members; writer selected',writer['sha256'],flush=True)
