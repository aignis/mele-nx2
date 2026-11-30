from pathlib import Path
import json,hashlib,subprocess,shutil,difflib
P=Path('/mnt/v/masseffect/me1-sw2/out/128-texture-identity'); S=P/'source';S.mkdir(exist_ok=True)
W=Path(__file__).resolve().parent
B=Path('/home/icasula/e2-t1404-merged'); A=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a')
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
h=lambda b:hashlib.sha256(b).hexdigest()
proof={}
for member in ['backend.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o']:
 data=subprocess.check_output([AR,'p',str(A),member]);assert data==(B/member).read_bytes();proof[member]=h(data)
(P/'source-verification.json').write_text(json.dumps({'base_archive':str(A),'sha256':h(A.read_bytes()),'exact_merged_members':proof},indent=2))
shutil.copy2(W/'texture_identity1520.h',S)
s=(B/'source/texture_cache.cpp').read_text();s='#include "texture_identity1520.h"\n'+s
anchor='namespace VideoCore {\n'
helper='''namespace VideoCore {
static thread_local uint32_t t1520_reason=Texture1520::Retire;
struct Reason1520 {uint32_t old=t1520_reason;explicit Reason1520(uint32_t r){t1520_reason=r;}~Reason1520(){t1520_reason=old;}};
static Texture1520::Event Identity1520(const Image& image,uint32_t kind,uint32_t reason,uint64_t bytes,uint64_t tick) {
 const auto& i=image.info;Texture1520::Event e{};
 e.uid=image.image_uid;e.address=i.guest_address;e.size=i.guest_size;e.bytes=bytes;e.hash=image.hash;
 // Legacy hash mixes full-image and small-prefix scopes and can be stale after writes.
 // Do not infer identity or full-content equality from this unqualified value.
 e.hash_valid=0;e.time_ns=T8::Profile::Now();e.tick=tick;e.kind=kind;e.reason=reason;
 e.width=i.size.width;e.height=i.size.height;e.depth=i.size.depth;e.format=uint32_t(i.pixel_format);
 e.type=uint32_t(i.type);e.levels=i.resources.levels;e.layers=i.resources.layers;e.samples=i.num_samples;
 e.pitch=i.pitch;e.tile=uint32_t(i.tile_mode);e.bits=i.num_bits;e.array_mode=uint32_t(i.array_mode);e.bank=i.bank_swizzle;e.alt_tile=i.alt_tile;
 return e;
}
'''
s=s.replace(anchor,helper,1)
s=s.replace('    image.Upload(image_copies, buffer, offset);','    image.Upload(image_copies, buffer, offset);\n    if(Texture1520::enabled.load(std::memory_order_relaxed) && Texture1520::capture.load(std::memory_order_relaxed))Texture1520::Push(Identity1520(image,Texture1520::Upload,Texture1520::CpuUpload,uploaded_bytes,scheduler.CurrentTick()));',1)
s=s.replace('        T487::EndCategory(scheduler);\n        image.flags &= ~ImageFlagBits::Dirty;','        T487::EndCategory(scheduler);\n        if(Texture1520::enabled.load(std::memory_order_relaxed) && Texture1520::capture.load(std::memory_order_relaxed))Texture1520::Push(Identity1520(depth,Texture1520::Upload,Texture1520::StencilUpload,image.info.guest_size,scheduler.CurrentTick()));\n        image.flags &= ~ImageFlagBits::Dirty;',1)
s=s.replace('        ++T31::evicted;\n        FreeImage(image_id);','        ++T31::evicted;\n        Reason1520 identity_reason{Texture1520::GC};\n        FreeImage(image_id);',1)
s=s.replace('void TextureCache::DeleteImage(ImageId image_id) {\n    Image& image = slot_images[image_id];','void TextureCache::DeleteImage(ImageId image_id) {\n    Image& image = slot_images[image_id];\n    if(Texture1520::enabled.load(std::memory_order_relaxed) && Texture1520::capture.load(std::memory_order_relaxed))Texture1520::Push(Identity1520(image,Texture1520::Evict,t1520_reason,image.info.guest_size,0));',1)
(S/'texture_cache.cpp').write_text(s)
s=(B/'source/backend.cpp').read_text();s='#include "texture_identity1520.h"\nextern "C" const char* pf_switch_status(void) __attribute__((weak));\n'+s
def replace_once(old,new):
 global s
 assert s.count(old)==1,old
 s=s.replace(old,new,1)
replace_once('owner.cache_writer=std::jthread([ptr=&owner](std::stop_token stop){', 'bool texture_on=false; if(FILE* option=std::fopen("sdmc:/me1/texture-identity.enable","r")){texture_on=std::fgetc(option)==\'1\';std::fclose(option); }\n auto texture_writer=std::make_shared<Texture1520::Writer>("sdmc:/me1/texture-identity1520.bin",texture_on);\n owner.cache_writer=std::jthread([ptr=&owner,texture_writer](std::stop_token stop){')
replace_once('auto generation=T521::pipelines.load','texture_writer->Drain();\n    auto generation=T521::pipelines.load')
replace_once('T8::Profile::snapshots.Reset();','T8::Profile::snapshots.Reset();\n   Texture1520::NewEpoch(T8::Profile::Now());')
replace_once('c.cache_boundary=true;','if(Texture1520::enabled.load()){Texture1520::capture.store(pf_switch_status && !std::strcmp(pf_switch_status(),"RUN"));\n    Texture1520::Presented(c.scheduler->GetMasterSemaphore()->KnownGpuTick(),now); }\n    c.cache_boundary=true;')
(S/'backend.cpp').write_text(s)
patch=''
for name in ['texture_cache.cpp','backend.cpp']:
 patch+=''.join(difflib.unified_diff((B/'source'/name).read_text().splitlines(True),(S/name).read_text().splitlines(True),fromfile='a/source/'+name,tofile='b/source/'+name))
patch+=''.join(difflib.unified_diff([], (S/'texture_identity1520.h').read_text().splitlines(True),fromfile='/dev/null',tofile='b/source/texture_identity1520.h'))
(P/'delta.patch').write_text(patch)
commands=[]
for o in json.loads((B/'merged-receipt.json').read_text())['objects']:
 if o['member'] not in proof:continue
 cmd=o['command'][:]
 ref=Path('/tmp/t1520-reference-'+o['member']);rcmd=cmd[:];rcmd[rcmd.index('-o')+1]=str(ref);rcmd[rcmd.index('-MF')+1]=str(ref)+'.d'
 with (P/(o['member']+'.reference.log')).open('w') as log:subprocess.run(rcmd,stdout=log,stderr=subprocess.STDOUT,check=True)
 assert ref.read_bytes()==(B/o['member']).read_bytes(), 'effective reference source mismatch'
 proof[o['member']+'-source-recompile']='byte-identical'
 cmd.insert(1,'-I'+str(S))
 for opt,value in [('-c',str(S/('backend.cpp' if o['member']=='backend.cpp.o' else 'texture_cache.cpp'))),('-o',str(P/o['member'])),('-MF',str(P/(o['member']+'.d')))]:cmd[cmd.index(opt)+1]=value
 commands.append({'member':o['member'],'command':cmd})
(P/'compile-commands.json').write_text(json.dumps(commands,indent=2))
for o in commands:
 with (P/(o['member']+'.log')).open('w') as log:r=subprocess.run(o['command'],stdout=log,stderr=subprocess.STDOUT)
 print(o['member'],r.returncode,flush=True)
 if r.returncode:raise SystemExit(1)
shutil.copy2(A,P/A.name)
subprocess.run([AR,'r',str(P/A.name)]+[str(P/o['member']) for o in commands],check=True)
(P/'source-verification.json').write_text(json.dumps({'base_archive':str(A),'sha256':h(A.read_bytes()),'exact_merged_members':proof},indent=2))
print('archive ready',flush=True)
