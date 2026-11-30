"""T1311 (protecciones de cierre Bink): stage corrected111 + isolated A/B.

Preserves exact104 exploration. No archive composition, NRO link or deployment.
"""
import argparse
import difflib
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import build

PACKAGE = Path('/mnt/v/masseffect/me1-sw2/out/t1286-compose111-corrected')
PAYLOAD = PACKAGE/'e3-inputs'
BASE111 = 'b058727772a5b4b1ec4223cb78d6ccbc3443b594709830026a1a799f5dc58b41'
NRO111 = '4b8862dedcb006feacb024698af37c0d3cbfa2e93f5baa31d8edad33a6764164'
COMMIT111 = '4fb1ce2902c6b7e6e45fc9aecadc8c48778ad171'


def combined_buffer(source):
    # Apply only the new A delta to the effective corrected111 source. Its
    # CommitSnapshot/CommitTick/SealSnapshots implementations remain present.
    original=(build.BASE/'tree/video_core/buffer_cache/buffer.cpp').read_text()
    delta=build.patch('src__video_core__buffer_cache__buffer.cpp.o',original)
    helpers=delta[delta.index('void StreamBuffer::Seal115'):delta.index('std::pair<u8*, u64> StreamBuffer::Map')]
    injection=delta[delta.index('    if (Candidate115::Preparing(scheduler))'):delta.index('    if (usage == MemoryUsage::DeviceLocal) T31::Peak')]
    source=build.once(source,'std::pair<u8*, u64> StreamBuffer::Map',helpers+'std::pair<u8*, u64> StreamBuffer::Map')
    source=build.once(source,'    if (usage == MemoryUsage::DeviceLocal) T31::Peak',injection+'    if (usage == MemoryUsage::DeviceLocal) T31::Peak')
    source=build.once(source,'(T1285::enabled ? 1 : 0)','((T1285::enabled || Candidate115::a) ? 1 : 0)')
    source=build.once(source,'if (T1285::enabled && !WaitPendingOperations','if ((T1285::enabled || Candidate115::a) && !WaitPendingOperations')
    source=build.once(source,'void StreamBuffer::CommitTick(u64 tick) {','''void StreamBuffer::CommitTick(u64 tick) {
    if(Candidate115::Preparing(scheduler)) tick=UINT64_MAX;''')
    return '#include "candidate115.h"\n'+source


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    o=args.out.resolve();o.mkdir(parents=True,exist_ok=False)
    receipt=json.loads((PACKAGE/'receipt.json').read_text())
    assert receipt['composition_commit']==COMMIT111
    assert build.sha(PACKAGE/'111-imported-snapshot-ME1.nro')==NRO111
    archive=PAYLOAD/'libshadps4_videocore_sw2.a';assert build.sha(archive)==BASE111
    payload=json.loads((PAYLOAD/'receipt.json').read_text())
    rows={row['member']:row for row in payload['objects']}
    members=json.loads((PACKAGE/'archive-members.json').read_text())
    # The archive identity is authoritative; verify its four corrected members
    # against both the payload receipt and extracted composed payload.
    extracted=o/'base-members';extracted.mkdir()
    subprocess.run([build.PREFIX+'ar','x',str(archive)],cwd=extracted,check=True)
    for m,row in rows.items():
        assert build.sha(extracted/m)==row['object_sha256']==build.sha(PAYLOAD/m),m
    plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/lto84/plan.json').read_text())
    source=o/'source';source.mkdir()
    for n in ['candidate115.h','barrier115.h','journal115.h']:shutil.copyfile(build.HERE/n,source/n)
    shutil.copyfile(PAYLOAD/'source/t1285_snapshot.h',source/'t1285_snapshot.h')
    h=source/'video_core/buffer_cache/buffer.h';h.parent.mkdir(parents=True)
    h.write_text(build.once((PAYLOAD/'source/video_core/buffer_cache/buffer.h').read_text(),
        '    void Commit();','    void Commit();\n    void Seal115(u64 tick);\n    void Rotate115();'))
    objects=[];diff=[]
    wanted=build.MEMBERS+['src__video_core__renderer_vulkan__vk_scheduler.cpp.o','src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o']
    for row in plan:
        m=row['member']
        if m not in wanted:continue
        c=row['original_command'].copy();original=Path(c[c.index('-c')+1])
        src=PAYLOAD/'source'/original.name if m in rows else original
        if m in rows:assert build.sha(src)==rows[m]['patched_sha256'],m
        text=src.read_text()
        if m.endswith(('__vk_scheduler.cpp.o','__vk_master_semaphore.cpp.o')):
            patched='#include "journal115.h"\n'+re.sub(r'(if\s*\([^\n]+?\)) (T514::DeviceLost\([^;]+;)',r'\1 {Journal115::Fatal(); \2}',text)
            assert patched.count('Journal115::Fatal()')>=1
        else:
            patched=combined_buffer(text) if m.endswith('__buffer.cpp.o') else build.patch(m,text)
        if m=='backend.cpp.o':
            patched=patched.replace('  next->gpu=std::make_unique<AmdGpu::Liverpool>();',
                '  Candidate115::Evidence("115 copy frozen enabled=%u default=OFF robustness2=exact104\\n",unsigned(T1285::enabled));\n  next->gpu=std::make_unique<AmdGpu::Liverpool>();')
        dst=source/original.name;dst.write_text(patched)
        diff.extend(difflib.unified_diff(text.splitlines(True),patched.splitlines(True),fromfile='a/'+original.name,tofile='b/'+original.name))
        c.insert(1,'-I'+str(source));c[c.index('-c')+1]=str(dst);c[c.index('-o')+1]=str(o/m);c[c.index('-MF')+1]=str(o/m)+'.d'
        objects.append(dict(member=m,base_source=str(src),base_source_sha256=build.sha(src),patched_sha256=build.sha(dst),command=c))
    (o/'source-delta-from111.patch').write_text(''.join(diff))
    for name in ['me1-115-a.cfg','me1-115-b.cfg','me1-imported-snapshot.cfg']:(o/name).write_text('0\n')
    (o/'prepare-receipt.json').write_text(json.dumps(dict(task='T1311 (protecciones de cierre Bink)',
        base_commit=COMMIT111,base_nro_sha256=NRO111,base_archive=str(archive),base_archive_sha256=BASE111,
        members=len(list(extracted.iterdir())),objects=objects,options=dict(A='OFF',B='OFF',copy='OFF, retained corrected111 option'),
        robustness2='UNCHANGED exact104; support/request/device-result evidence added; no C option',
        D='excluded by T1315; no D candidate',
        status='SOURCE STAGED; NOT A SWITCH PACKAGE; NO COMPOSITION OR DEPLOY AUTHORIZED',
        checks_pending=['combined A plus copy lifetime regression','native object compilation','real Vulkan A/B','single review','integration/me1 link','performance bank']),indent=2)+'\n')
    print('PASS corrected111 NRO/archive/member identity; A/B staged, copy OFF, no C; no composition')

if __name__=='__main__':main()
