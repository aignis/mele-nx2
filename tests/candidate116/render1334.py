"""Add effective rendering attachments, including loadOp clears, to1334 stage."""
import argparse,json,shutil,subprocess
from pathlib import Path
from build import HERE,PREFIX,sha
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);a=ap.parse_args();o=a.stage.resolve();receipt=json.loads((o/'native-receipt.json').read_text())
 row=next(r for r in receipt['objects'] if r['member'].endswith('__vk_scheduler.cpp.o'))
 dst=o/'source/vk_scheduler.cpp';s=dst.read_text();assert 'Blackbox116::Rendering(' not in s
 s=s.replace('namespace Vulkan {','#include "render116.h"\nnamespace Vulkan {');anchor='    current_cmdbuf.beginRendering(rendering_info);';assert anchor in s;s=s.replace(anchor,'    Blackbox116::Rendering(rendering_info);\n'+anchor);dst.write_text(s)
 shutil.copyfile(HERE/'render116.h',o/'source/render116.h');c=row['command']
 with (o/(row['member']+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=subprocess.STDOUT,check=True)
 row.update(source_sha256=sha(dst),object_sha256=sha(o/row['member']))
 lib=o/'libshadps4_videocore_sw2.a';subprocess.run([PREFIX+'ar','rD',str(lib),str(o/row['member'])],check=True);subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
 receipt.update(archive_sha256=sha(lib),rendering_hook='Scheduler::BeginRendering effective attachments: renderArea/layers/viewMask, color/depth/stencil imageView and resolveImageView, layouts, loadOp/storeOp and clearValue by value')
 (o/'native-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS native1334 attachments',sha(lib))
if __name__=='__main__':main()
