"""Version resource metadata and serialize the portable program by value on both host paths."""
from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');path='video_core/renderer_vulkan/vk_pipeline_serialization.cpp';B='17feab403969d90aca6a0e206d6b1325fe2f4a70';s=subprocess.check_output(['git','-C',str(R),'show',B+':renderer/base133/base/'+path]).decode()
def replace_functions(s,signature,body):
 count=0;offset=0
 while True:
  a=s.find(signature,offset)
  if a<0:break
  begin=s.index('{',a);depth=1;end=begin+1
  while depth:
   if s[end]=='{':depth+=1
   elif s[end]=='}':depth-=1
   end+=1
  s=s[:begin]+body+s[end:];offset=begin+len(body);count+=1
 return s,count
serialize='''{
    Serialization::Writer srt{ar};
    srt.Write(SRT_PROGRAM_MAGIC);
    srt.Write(SRT_PROGRAM_VERSION);
    srt.Write(flattened_bufsize_dw);
    srt.Write(program);
}'''
deserialize='''{
    try {
        Serialization::Reader srt{ar};
        u32 magic{}, version{};
        srt.Read(magic); srt.Read(version);
        if (magic != SRT_PROGRAM_MAGIC || version != SRT_PROGRAM_VERSION) return false;
        PersistentSrtInfo candidate;
        srt.Read(candidate.flattened_bufsize_dw);
        srt.Read(candidate.program);
        if (!ValidateSrtProgram(candidate.program, candidate.flattened_bufsize_dw)) return false;
        *this = std::move(candidate);
        return true;
    } catch (const std::exception&) { return false; }
}'''
s,a=replace_functions(s,'void PersistentSrtInfo::Serialize(Serialization::Archive& ar) const',serialize);s,b=replace_functions(s,'bool PersistentSrtInfo::Deserialize(Serialization::Archive& ar)',deserialize);assert a==b==2
s=s.replace('ShaderMetaVersion = 478u','ShaderMetaVersion = 479u').replace('ShaderBinaryVersion = 478u','ShaderBinaryVersion = 479u');assert 'RegisterWalkerCode(' not in s
p=O/'candidate'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(s.encode());(O/'cache-adaptation.json').write_text(json.dumps(dict(metadata_version=479,binary_version=479,program_version=2,portable_serializers=a,portable_deserializers=b,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),ready=False),indent=2));print('cache adaptation prepared')
