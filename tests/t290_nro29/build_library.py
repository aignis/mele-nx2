from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t290/library';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e2-t272-nro27/out/t272/library-final');m=json.loads((B/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(B/'libshadps4_videocore_sw2.a')==m['archive_sha256']
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=O/'libshadps4_videocore_sw2.a';shutil.copyfile(B/lib.name,lib)
flags=m['objects'][0]['command'];flags=flags[1:flags.index('-c')];flags=['-I'+str(R/'renderer/switch_videocore/diagnostics'),*flags]
receipts=[]
for rel in ['buffer_cache/buffer.cpp','texture_cache/texture_cache.cpp']:
 s=(B/'overlay/src/video_core'/rel).read_text()
 if rel.endswith('buffer.cpp'):
  assert s.count('        M2::Snapshot(allocator,"destroy");')==1;s=s.replace('        M2::Snapshot(allocator,"destroy");','')
  block='    #ifdef __SWITCH__\n    if (result != VK_SUCCESS) (void)lift_session_failure("buffer","vmaCreateBuffer",static_cast<int32_t>(result),buffer_ci_unsafe.size,-1,alloc_ci.memoryTypeBits);\n    #endif\n'
  assert s.count(block)==2;s=s.replace(block,'')
 dst=O/'overlay/src/video_core'/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(s)
 obj=O/('src__video_core__'+rel.replace('/','__')+'.o');c=[m['objects'][0]['command'][0],*flags,'-c',str(dst),'-o',str(obj)]
 with (O/(obj.name+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 subprocess.run([ar,'r',str(lib),str(obj)],check=True);receipts.append(dict(source=str(dst),sha256=sha(dst),object_sha256=sha(obj),command=c))
# The OOM diagnostic archive member includes t196_buffer_diag.cpp.
names=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();member='platform.o'
obj=O/member;c=[m['objects'][0]['command'][0],*flags,'-c',str(R/'renderer/switch_videocore/platform.cpp'),'-o',str(obj)]
with (O/(member+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
subprocess.run([ar,'r',str(lib),str(obj)],check=True);subprocess.run([ar,'s',str(lib)],check=True)
receipts.append(dict(source='renderer/switch_videocore/platform.cpp',object_sha256=sha(obj),command=c))
changed=[n for n in names if subprocess.check_output([ar,'p',str(lib),n])!=subprocess.check_output([ar,'p',str(B/lib.name),n])]
(R/'tests/t290_nro29/evidence/library.json').write_text(json.dumps(dict(base_archive_sha256=m['archive_sha256'],archive_sha256=sha(lib),changed_members=changed,objects=receipts),indent=2))
print('PASS library',sha(lib),flush=True)
