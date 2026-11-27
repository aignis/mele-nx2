from pathlib import Path
import hashlib,json,re
METHOD="""    [[nodiscard]] size_t RemainingBytes() const {
        return offset <= container.size() ? container.size() - offset : 0;
    }

"""
def archive(text):
 if 'RemainingBytes()' not in text:text=text.replace('    [[nodiscard]] size_t SizeBytes() const {',METHOD+'    [[nodiscard]] size_t SizeBytes() const {')
 assert 'RemainingBytes()' in text
 return text
def serializer(text):
 text=re.sub(r'void PersistentSrtInfo::Serialize.*?(?=void StageSpecialization::Serialize)', '#include "t235_srt_serialization.inc"\n\n',text,flags=re.S)
 text=text.replace('Version = 478u','Version = 479u')
 text=text.replace('    spec.Deserialize(ar);\n    info.Deserialize(ar);','    if(!spec.Deserialize(ar) || !info.Deserialize(ar))return false;')
 if '#include "t235_srt_format.h"' not in text:text='#include "t235_srt_format.h"\n#include <stdexcept>\n'+text
 assert 'srt.Write(this' not in text and 'srt.Read(this' not in text
 return text
def prepare(include,project,source,receipt):
 include=Path(include);project=Path(project)
 for name in ['t235_srt_format.h','t235_srt_serialization.inc']:
  import shutil;shutil.copyfile(project/'renderer/switch_videocore/include'/name,include/name)
 p=include/'common/serdes.h';p.write_text(archive(p.read_text()))
 p=include/'t8_cache_identity.h';old=p.read_text();rows={}
 # Native serializer identity derives from the old compiler/ABI identity plus actual new sources.
 inputs={str(x.relative_to(project)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [project/'scripts/t588_srt_format.py',project/'renderer/switch_videocore/include/t235_srt_format.h',project/'renderer/switch_videocore/include/t235_srt_serialization.inc']}
 serial_hash=hashlib.sha256(source.encode()).hexdigest()
 def derive(m):
  base=m[1];digest=hashlib.sha256(b'T588-portable-SRT-v1\0'+base.encode()+json.dumps(inputs,sort_keys=True).encode()+serial_hash.encode()).hexdigest();rows[base]=digest;return '#define T8_CACHE_ID "'+digest+'"'
 p.write_text(re.sub(r'#define T8_CACHE_ID "([0-9a-f]{64})"',derive,old))
 Path(receipt).write_text(json.dumps({'derivation':'SHA256(T588-portable-SRT-v1, base identity, source hashes, actual serializer)','identities':rows,'inputs':inputs,'serializer_sha256':serial_hash,'package_blobs_modified':False},indent=2))
