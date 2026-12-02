"""Replace six members in the accumulated T2068 archive, retaining all others."""
import pathlib,json,hashlib,subprocess,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2098-f2';W=R/'out/wt-e2-fixed';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
base=json.loads((W/'metadata/t2068/package.json').read_text());objects=json.loads((O/'objects.json').read_text());rows=objects['objects'];assert len(rows)==6
src=pathlib.Path(base['library']['path']);assert sha(src)==base['library']['sha256'];target=O/'libvideocore-f2.a';assert not target.exists();shutil.copy2(src,target)
names=subprocess.check_output([ar,'t',str(src)],text=True).splitlines();assert len(names)==187 and len(set(names))==187
replaced={x['member']:x for x in rows};assert all(x in names for x in replaced)
subprocess.run([ar,'r',str(target)]+[x['path'] for x in rows],check=True)
assert subprocess.check_output([ar,'t',str(target)],text=True).splitlines()==names
members=[]
for m in names:
 h=hashlib.sha256(subprocess.check_output([ar,'p',str(target),m])).hexdigest()
 expected=replaced[m]['sha256'] if m in replaced else next(x['sha256'] for x in base['library']['members'] if x['member']==m)
 assert h==expected,(m,h,expected)
 members.append(dict(member=m,sha256=h,provenance='T2098 generated receipt' if m in replaced else 'T2068 member retained by hash; original provenance unchanged'))
assert sha(src)==base['library']['sha256']
f1=R/'out/t2033-f1/F1-runtime-ME1.nro';assert sha(f1)=='f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264'
result=dict(task='T2098',status='PASS_TARGETED_COMBINED_OBJECTS_AND_ARCHIVE',source_commit=objects['source_commit'],library=dict(path=str(target),bytes=target.stat().st_size,sha256=sha(target),base=str(src),base_sha256=sha(src),members=members),runtime=base['runtime'],replacements=rows,retained_members=181,bank='T2093 bank reused; no duplicate execution',nro=False,ftp=False,thor=False,issue_5112_ready=False,limits=['Partial provenance; inherited members unchanged, no global PASS.','2.3 incomplete and Thor pending T2097; no phase F2 completion or physical claim.'])
(O/'package.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(members),sha(target))
