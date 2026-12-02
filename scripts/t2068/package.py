"""Package the accumulated renderer library; never link an NRO."""
import pathlib,json,hashlib,subprocess,shutil,datetime
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2068-f2');ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
d=json.loads((O/'objects.json').read_text());rows=d['objects'];assert len(rows)==9
base=pathlib.Path('/tmp/me1-build/t1980/libvideocore.a');target=O/'libvideocore-f2.a';before=sha(base)
shutil.copy2(base,target)
old=subprocess.check_output([ar,'t',str(base)],text=True).splitlines();assert len(old)==len(set(old))
renderer=[r for r in rows if r['member']!='lift_videocore_bridge.o'];assert all(r['member'] in old for r in renderer)
subprocess.run([ar,'r',str(target)]+[r['path'] for r in renderer],check=True)
new=subprocess.check_output([ar,'t',str(target)],text=True).splitlines();assert new==old
replacements={r['member']:r for r in renderer};members=[]
for m in new:
 b=subprocess.check_output([ar,'p',str(target),m]);h=hashlib.sha256(b).hexdigest()
 if m in replacements:assert h==replacements[m]['sha256']
 else:assert h==hashlib.sha256(subprocess.check_output([ar,'p',str(base),m])).hexdigest()
 members.append(dict(member=m,sha256=h,provenance='T2068 generated receipt' if m in replacements else 'inherited F1 archive; hash conserved, no new accreditation'))
assert sha(base)==before
runtime=next(r for r in rows if r['member']=='lift_videocore_bridge.o');assert sha(runtime['path'])==runtime['sha256']
result=dict(task='T2068',source_commit=d['source_commit'],status='PASS_TARGETED_COMBINED_OBJECTS_AND_ARCHIVE',library=dict(path=str(target),sha256=sha(target),bytes=target.stat().st_size,base=str(base),base_sha256=before,members=members),runtime=runtime,replacements=rows,banks='T2003/T2004/T2040 PASS inherited; not repeated',nro=False,physical=False,limits=['No global provenance PASS; unchanged archive members conserved by hash only.','F1 unchanged; F2 NRO must wait for F1 close.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'package.json').write_text(json.dumps(result,indent=2));print(result['status'],len(new),sha(target),flush=True)
