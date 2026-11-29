"""Read-only provenance audit; no build, QEMU, device or deployment actions."""
from pathlib import Path
import hashlib,json,subprocess,shutil
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def git(*args,cwd=ROOT):
    return subprocess.check_output(['git',*args],cwd=cwd)
def read(p):return json.loads(Path(p).read_text())
def members(p):
    result={};long=b''
    with Path(p).open('rb') as f:
        assert f.read(8)==b'!<arch>\n'
        while header:=f.read(60):
            assert len(header)==60 and header[58:]==b'`\n'
            size=int(header[48:58]);data=f.read(size)
            assert len(data)==size
            if size%2:f.read(1)
            name=header[:16].decode().strip()
            if name=='//':long=data;continue
            if name in ['/','/SYM64/']:continue
            if name.startswith('/'):
                offset=int(name[1:]);name=long[offset:].split(b'/\n',1)[0].decode()
            else:name=name.rstrip('/')
            assert name not in result
            result[name]=hashlib.sha256(data).hexdigest()
    return result

def main():
    out=ROOT/'out/t940';out.mkdir(parents=True,exist_ok=True)
    free=shutil.disk_usage('/mnt/c').free
    assert free>=20_000_000_000
    base='885e9288';recovery='474e73ff';diag='69987ca3';old='f1edfded'
    full={v:git('rev-parse',v).decode().strip() for v in [base,recovery,diag,old,'integration/me1','333b2ba0']}
    assert git('rev-parse',diag+'^')==git('rev-parse',base)
    sources=['renderer/switch_videocore/diagnostics/t718_image_recovery.h','renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp','renderer/switch_videocore/nro32/src/video_core/texture_cache/image.cpp']
    source_hashes={}
    for source in sources:
        b=git('show',base+':'+source);assert b==git('show',recovery+':'+source)
        source_hashes[source]=hashlib.sha256(b).hexdigest()
    # Candidate source tree is exactly T881; this audit is the only addition.
    assert not git('diff',diag,'HEAD','--','renderer','runtime')
    receipt_paths={
        't718':Path('/home/icasula/e1-t718-safe-recovery/out/t718/delivery.json'),
        't718_bank':Path('/home/icasula/e1-t718-safe-recovery/out/t718/bank.json'),
        't774':Path('/home/icasula/e3-t718-memory72/tests/t718/evidence/memory72.json'),
        't881':Path('/home/icasula/e3-t881-graphics72/out/t881/delivery.json'),
        '72':Path('/home/icasula/e2-t72-all-in-one/out/t72/delivery.json'),
        '80b':Path('/home/icasula/e2-t80b-nro/out/t80b/delivery.json'),
        '80b_analysis':Path('/mnt/v/masseffect/me1-sw2/out/80b-oom-analysis.json'),
        't882':Path('/home/icasula/e1-t72-cpu-port/out/t72_cpu/delivery.json')}
    rec={k:read(p) for k,p in receipt_paths.items()}
    assert rec['72']['source_commit']==full[base] and rec['80b']['source_commit']==full[old]
    for row in rec['t718']['objects']:assert sha(row['object'])==row['sha256']
    for row in rec['t881']['objects']:assert sha(row['path'])==row['sha256']
    lib72=Path('/home/icasula/e2-t72-all-in-one/out/t72/library/libshadps4_videocore_sw2.a')
    lib881=Path(rec['t881']['library']);lib80=Path(rec['80b_analysis']['renderer_archive'])
    assert sha(lib72)==rec['72']['library_sha256']
    assert sha(lib881)==rec['t881']['sha256'] and sha(lib80)==rec['80b_analysis']['archive_sha256']
    a,b,c=members(lib72),members(lib881),members(lib80)
    assert a.keys()==b.keys()
    changed=[name for name in a if a[name]!=b[name]]
    assert set(changed)=={Path(x['path']).name for x in rec['t881']['objects']}
    for x in rec['t881']['objects']:assert b[Path(x['path']).name]==x['sha256']
    original_object_identity={Path(x['object']).name:dict(original=x['sha256'],in_72=a[Path(x['object']).name],byte_identical=a[Path(x['object']).name]==x['sha256']) for x in rec['t718']['objects']}
    image='src__video_core__texture_cache__image.cpp.o'
    assert c[image]==rec['80b_analysis']['image_object_sha256']
    assert 'ASSERT_MSG(result == VK_SUCCESS' in git('show',old+':'+sources[-1]).decode().splitlines()[131]
    retry=rec['80b_analysis']['recorded']['retry']
    assert retry['returned_to_driver']=='0' and retry['suballocations_freed']=='55'
    inventory={}
    # Preserve local changes: inspect status only, never stash/reset/checkout them.
    for path in ['/home/icasula/e2-integration-me1','/home/icasula/e1-t718-safe-recovery','/home/icasula/e3-t881-graphics72','/home/icasula/e1-t72-cpu-port','/home/icasula/e2-t80b-nro','/mnt/v/masseffect/me1-sw2']:
        status=git('status','--porcelain=v1','--untracked-files=normal',cwd=path).decode()
        inventory[path]=dict(status=status,entries=len(status.splitlines()),head=git('rev-parse','HEAD',cwd=path).decode().strip())
    (out/'local-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    patch=out/'minimal-72-t881.patch'
    patch.write_bytes(git('diff','--binary',base,diag))
    result=dict(task='T940',status='READY_FOR_COMPOSITION_AND_QEMU_NOT_OOM_VALIDATED',commits=full,
        integration_method='Clean worktree from integration/me1, ff-only to exact72, cherry-pick only T881; integration/me1 itself unchanged',
        duplicate_recovery_avoided=True,source_hashes=source_hashes,delta_patch=dict(path=str(patch),sha256=sha(patch)),
        receipts={k:dict(path=str(p),sha256=sha(p)) for k,p in receipt_paths.items()},
        libraries={str(p):sha(p) for p in [lib72,lib881,lib80]},
        changed_archive_members=changed,unchanged_members=len(a)-len(changed),
        t718_source_already_in_72=True,t718_original_vs72_objects=original_object_identity,
        minimal_delta='72 exact + 69987ca3 only: bounded persistent image OOM diagnostics; no new recovery algorithm',
        evidence=dict(t718_controlled_bank_status=rec['t718_bank']['status'],t718_controlled_cases=len(rec['t718_bank']['runs']),
            t774_status=rec['t774']['status'],old_failure=rec['80b_analysis']['recorded']['fatal'],retry=retry),
        t882=dict(included=False,required_for_renderer=False,
            conditional_dependency='Only if selecting ABI3 CPU corpus/PC port: matched 466-object corpus, all ABI3 bridges including lift_fixed720_probe, FAST_HLE=1 policy audit and Linux platform rebuild; never mix ABI3 corpus with inherited72 runtime'),
        next_control='Reuse exact72 approved QEMU CPU/HLE VC mock command with same configuration; a smoke pass does not execute the Switch GPU renderer or validate image OOM recovery. No QEMU executed by T940.',
        limits=['T718 success is controlled Vulkan/VMA occupancy, not the 80b scene.',
            '72 recovery sources match T718 exactly; rebuilt72 object bytes differ from original T718 delivery, so do not overlay the old pair.',
            '55 retired allocations and zero returned bytes do not establish a 64 quota failure.',
            'Image descriptor and per-block occupancy of physical failure remain unknown; denied VkDeviceMemory size is not image requirements.',
            '80b physical facts reused from saved analysis; raw console logs not independently rediscovered in this audit.',
            'T881 adds evidence, not an accredited solution for physical OOM; 10-minute console milestone pending.',
            'No CPU optimization, clocks, T882, build, QEMU, NRO, FTP or installation.'],
        inventory_sha256=sha(out/'local-inventory.json'),c_free_before=free,c_free_after=shutil.disk_usage('/mnt/c').free)
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],'changed_members',len(changed),'unchanged',len(a)-len(changed),'inventory_entries',{p:v['entries'] for p,v in inventory.items()},flush=True)
if __name__=='__main__':main()
