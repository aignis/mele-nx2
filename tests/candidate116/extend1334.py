"""T1334 (caja negra de comandos): rebuild joint116 with observed completion times."""
import argparse,json,re,shutil,subprocess
from pathlib import Path
from build import HERE,PREFIX,sha
METHODS='copyBuffer|copyImage|copyBufferToImage|copyImageToBuffer|fillBuffer|updateBuffer|clearColorImage|clearDepthStencilImage|blitImage|pipelineBarrier2'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
 receipt=json.loads((a.base/'native-receipt.json').read_text());assert sha(a.base/'libshadps4_videocore_sw2.a')==receipt['archive_sha256']
 shutil.copytree(a.base/'source',o/'source');shutil.copyfile(a.base/'base-t8_oom_diag.cpp',o/'base-t8_oom_diag.cpp')
 for f in ['blackbox116.h','capture116.h','commands116.h']:shutil.copyfile(HERE/f,o/'source'/f)
 rows={r['member']:r for r in receipt['objects']};plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
 added=[]
 for r in plan:
  if not r['member'].startswith('src__video_core__') or 'original_command' not in r or r['member'] in rows:continue
  c=r['original_command'];p=Path(c[c.index('-c')+1]);s=p.read_text()
  if re.search(r'\.('+METHODS+r')\(',s):
   added.append(dict(member=r['member'],source=str(p),source_sha256=sha(p)));shutil.copyfile(p,o/'source'/p.name);rows[r['member']]=dict(member=r['member'],command=c.copy())
 hooks=[]
 for row in rows.values():
  c=row['command'].copy();p=Path(c[c.index('-c')+1]);dst=o/'source'/p.name;s=dst.read_text()
  def wrap(m):
   hooks.append(dict(member=row['member'],method=m[2],receiver=m[1]));return 'Blackbox116::Command('+m[1]+').'+m[2]+'('
  s=re.sub(r'\b(cmdbuf|cmd|scheduler\.CommandBuffer\(\)|scheduler->CommandBuffer\(\))\.('+METHODS+r')\(',wrap,s)
  # Insert after Vulkan platform configuration, before namespaces/functions.
  if 'Blackbox116::Command(' in s:
   if p.name=='backend.cpp':
    anchor='#include "video_core/renderer_vulkan/vk_swapchain.h"';assert anchor in s;s=s.replace(anchor,anchor+'\n#include "commands116.h"')
    match=None
   else:
    match=re.search(r'^namespace (?:Vulkan|VideoCore)\s*\{',s,re.M)
   if match:s=s[:match.start()]+'#include "commands116.h"\n'+s[match.start():]
   elif p.name!='backend.cpp':
    # Backend has its own anonymous namespace after all platform includes.
    match=re.search(r'^namespace\s*\{',s,re.M);assert match,p.name;s=s[:match.start()]+'#include "commands116.h"\n'+s[match.start():]
  if p.name=='vk_master_semaphore.cpp':
   assert '        counter = cntr;' in s;s=s.replace('        counter = cntr;','        Blackbox116::Observed(cntr,1);\n        counter = cntr;')
   target='    T63::Result(static_cast<int32_t>(result));';assert target in s
   s=s.replace(target,'    if(result==vk::Result::eSuccess) Blackbox116::Observed(tick,2);\n'+target)
  dst.write_text(s);c.insert(1,'-I'+str(o/'source'));c[c.index('-c')+1]=str(dst);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
  with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
  row.update(command=c,source_sha256=sha(dst),object_sha256=sha(o/row['member']));print('PASS',row['member'],flush=True)
 lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(a.base/lib.name,lib)
 subprocess.run([PREFIX+'ar','rD',str(lib),*[str(o/m) for m in rows]],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
 receipt.update(task='T1334 (caja negra de comandos)',archive_sha256=sha(lib),objects=list(rows.values()),added_sources=added,command_hooks=hooks)
 (o/'native-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print('PASS joint1334',sha(lib))
if __name__=='__main__':main()
