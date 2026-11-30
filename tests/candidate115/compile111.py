"""Compile the staged T1311 payload; no NRO composition or deployment."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from build import PREFIX, sha
from prepare111 import BASE111, COMMIT111, NRO111

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);a=ap.parse_args()
    o=a.stage.resolve();receipt=json.loads((o/'prepare-receipt.json').read_text())
    assert receipt['base_commit']==COMMIT111 and receipt['base_nro_sha256']==NRO111
    archive=Path(receipt['base_archive']);assert sha(archive)==receipt['base_archive_sha256']==BASE111
    for row in receipt['objects']:
        assert sha(Path(row['base_source']))==row['base_source_sha256']
        command=row['command'];src=Path(command[command.index('-c')+1])
        assert sha(src)==row['patched_sha256']
        with (o/(row['member']+'.log')).open('w') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
        obj=o/row['member']
        assert 'AArch64' in subprocess.check_output([PREFIX+'readelf','-h',str(obj)],text=True)
        assert '.gnu.lto_' not in subprocess.check_output([PREFIX+'readelf','-SW',str(obj)],text=True)
        row['object_sha256']=sha(obj)
        print('PASS native',row['member'],flush=True)
    lib=o/'libshadps4_videocore_sw2.a';shutil.copyfile(archive,lib)
    subprocess.run([PREFIX+'ar','rD',str(lib),*[str(o/r['member']) for r in receipt['objects']]],check=True)
    subprocess.run([PREFIX+'ranlib','-D',str(lib)],check=True)
    verify=o/'verify';verify.mkdir(exist_ok=True)
    subprocess.run([PREFIX+'ar','x',str(lib)],cwd=verify,check=True)
    base=o/'base-members';changed=[p.name for p in base.iterdir() if sha(p)!=sha(verify/p.name)]
    assert sorted(changed)==sorted(r['member'] for r in receipt['objects'])
    receipt.update(archive_sha256=sha(lib),changed=changed,unchanged=receipt['members']-len(changed),
        status='NATIVE ARCHIVE ONLY; UNREVIEWED; VULKAN A/B AND BANK PENDING; NO NRO OR DEPLOY')
    (o/'native-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('PASS corrected111 native archive; no NRO linked or deployed',flush=True)

if __name__=='__main__':main()
