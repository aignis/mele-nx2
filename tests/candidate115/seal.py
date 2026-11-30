"""Seal the joint T1315 Switch payload and evidence for E2's single review."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from build import HERE, sha

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--producer',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    producer=a.producer.resolve();stage=producer/'t1315-final-v2';o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
    native=json.loads((stage/'native-receipt.json').read_text())
    assert sha(stage/'libshadps4_videocore_sw2.a')==native['archive_sha256']
    assert native['unchanged']==177 and len(native['changed'])==9
    assert json.loads((stage/'controls/receipt.json').read_text())['status']=='PASS'
    for n in ['source','controls']:
        shutil.copytree(stage/n,o/n,ignore=shutil.ignore_patterns('*.o','*.o.d'))
    for n in ['libshadps4_videocore_sw2.a','native-receipt.json','prepare-receipt.json','source-delta-from111.patch']:
        shutil.copyfile(stage/n,o/n)
    for row in native['objects']:
        m=row['member'];assert sha(stage/m)==row['object_sha256']
        shutil.copyfile(stage/m,o/m)
        dst=o/'base-source'/Path(row['base_source']).name;dst.parent.mkdir(exist_ok=True)
        assert sha(Path(row['base_source']))==row['base_source_sha256'];shutil.copyfile(row['base_source'],dst)
    shutil.copytree(HERE,o/'recipe',ignore=shutil.ignore_patterns('__pycache__'))
    checks=o/'checks';checks.mkdir()
    for n in ['t1315-checks','t1315-journal-check','t1315-destinations','t1315-negative']:
        shutil.copytree(producer/n,checks/n,ignore=shutil.ignore_patterns('unit','config','journal','capture','*.o','core*'))
    gpu=checks/'gpu';gpu.mkdir()
    for name,folder in [('off-direct',producer/'t1315-gpu/off-direct'),('ab-direct',producer/'t1315-gpu/ab-direct'),
                        ('ab-indirect',producer/'t1315-gpu-indirect/ab-indirect'),('ab-image',producer/'t1315-gpu-image/ab-image')]:
        for mode in ['success','witness']:
            result=json.loads((folder/mode/'result.json').read_text());assert result['status']=='PASS'
            assert (folder/mode/'after-binding-2.bin').read_bytes()==(folder/mode/'expected.bin').read_bytes()
        shutil.copytree(folder,gpu/name,ignore=shutil.ignore_patterns('*.o','capture','core*'))
    for mode,enabled in [('default',False),('ab',True)]:
        dest=o/'configs'/mode;dest.mkdir(parents=True)
        for n in ['me1-115-a.cfg','me1-115-b.cfg']:(dest/n).write_text('1\n' if enabled else '0\n')
        (dest/'me1-imported-snapshot.cfg').write_text('0\n')
    recipe=dict(task='T1315 (protecciones de cierre Bink)',candidate=115,status='JOINT PAYLOAD; SINGLE REVIEW REQUIRED; NO DEPLOY',
        branch='relevo/da9869',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=HERE,text=True).strip(),
        reference=dict(commit=native['base_commit'],nro_sha256=native['base_nro_sha256'],archive_sha256=native['base_archive_sha256'],
                       directory='/mnt/v/masseffect/me1-sw2/out/t1286-compose111-corrected'),
        archive='libshadps4_videocore_sw2.a',archive_sha256=native['archive_sha256'],changed=native['changed'],unchanged=177,
        config=dict(default='A OFF, B OFF, copy OFF; independent files frozen before Liverpool construction',
                    bench='configs/ab: A ON, B ON, copy OFF',restart_required=True,
                    robustness2='exact104 required/requested values intact; support and createDevice result logged; no C',D='absent'),
        composition=[
            'Use integration/me1 at /home/icasula/e1-spin-fastpath/src; clean run-link in a NEW output directory.',
            'Reuse exact corrected111 runtime, flags and other libraries from the reference receipt. Replace ONLY videocore archive with this whole sealed archive; do not combine loose candidate objects.',
            'No CPU, HLE, profiler, LTO, D or other-candidate changes. Candidate copy option stays OFF.',
            'Receipt must identify linked archive hash, ELF, map, NRO, build identity and check_nro result. Preserve corrected111.',
            'One review of this joint delta and effective link. No FTP or request for physical execution. Performance threshold remains >=25 FPS with A+B and copy OFF, through loader 2 and cartela; not established by this host bank.'
        ],journal=dict(files=['candidate115.log','candidate115-journal.log','candidate115-final.log'],
            periodic_ms=1000,publish='GPU recording thread OnSubmit publishes an atomic CPU snapshot; independent writer continues when it stalls',
            schema=['A','B','copy','preparations','kept_retirements','arena_rotations','barriers','invalid_destinations','considered','copied','bytes','excluded','dirty','image','pressure','uncertain'],
            continuity='record, ms, seq, published_ms and coherent distinguish recording continuity from stale state; CPU records do not prove GPU completion',
            durability='raw write; periodic fsync checkpoint, dedicated preopened fatal descriptor with one failure sync; no fsync on normal GPU events',
            gap111='56.655 seconds between the last 1024-submit-gated aggregate and failure; unsampled tail, not proven write loss'),
        tests=dict(unit='ASan/UBSan extracted arena methods plus A/copy, intermediate Finish, last use, callback readbacks, wrap/rotation, OFF and nested scopes',
            gpu='lavapipe original captured shader: OFF direct, A+B direct/indirect; real image clear/copy pixel and deferred destruction; complete 512-byte shader output; negative early retirement detected',
            destinations='actual complete-range checker: adjacent mapping union, hole, missing last byte, overflow/no-write; 32 details per opcode, total count retained',
            journal='periodic tail after source stops updating, explicit failure and SIGKILL preserve coherent rows',
            controls='five original objects recompiled/reused with exact base hash; four corrected111 sealed objects; nine native AArch64 non-LTO objects'),
        limits=['No Horizon/SD persistence or performance validation for115; no DeviceLost fix claim',
                'Arena allocation/destruction adapters in the ASan fixture; real Vulkan source-lifetime/image tests validate deferred policy, not the full Horizon allocator',
                'Hard power loss can lose data after the last successful checkpoint; io_errors exposes filesystem failures',
                'A may increase allocation pressure by retaining/rotating pending arena generations; bank required'])
    (o/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
    files={str(p.relative_to(o)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(o.rglob('*')) if p.is_file()}
    (o/'manifest.json').write_text(json.dumps(files,indent=2)+'\n')
    assert all(sha(o/n)==v['sha256'] for n,v in files.items())
    print('PASS joint Switch package sealed:',len(files),'files, archive',native['archive_sha256'])

if __name__=='__main__':main()
