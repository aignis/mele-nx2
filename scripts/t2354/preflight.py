"""Read-only space/configuration preflight; prepares AF link templates, never generates or runs game.
Run on Windows: python scripts/t2354/preflight.py --output V:/masseffect/me1-sw2/out/<new-directory>
"""
from pathlib import Path
import argparse,datetime,hashlib,json,shutil,subprocess,sys
ROOT=Path('V:/masseffect/me1-sw2');W=ROOT/'out/wt-e2-fixed'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
    drives={d:shutil.disk_usage(d+':/').free for d in ['C','V']}
    wsl=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',"import shutil,json;print(json.dumps({p:dict(zip(['total','used','free'],shutil.disk_usage(p))) for p in ['/','/tmp']}))"],text=True))
    vhd=Path.home()/'AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx'
    state=dict(task='T2354',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),windows_free_bytes=drives,wsl=wsl,vhdx=dict(path=str(vhd),bytes=vhd.stat().st_size),output=str(out),temporary_objects='/tmp/me1-build/t2354',finals='/mnt/v/masseffect/build/t2354-f4',no_cleanup=True)
    (out/'space.json').write_text(json.dumps(state,indent=2)+'\n')
    assert min(drives.values())>40*1024**3 and wsl['/tmp']['free']>40*1024**3,'Build space threshold failed'
    # AF control identity and separate link templates from the already accepted T2352 recipe.
    dest=out/'af-control';linux=str(dest).replace('V:', '/mnt/v').replace('\\','/')
    subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/wt-e2-fixed/scripts/t2352/compose.py','--output',linux],check=True)
    cfg=read(W/'metadata/tasks/T2330/verification.json')['configuration'];asset=Path(cfg['asset'].replace('/mnt/v/','V:/'))
    assert asset.read_bytes()==b'0\n' and sha(asset)==cfg['sha256']
    delivery=read(ROOT/'out/t2348-memory-order/delivery.json')
    for name,h in delivery['artifacts'].items():assert sha(ROOT/'out/t2348-memory-order'/name)==h,name
    config=dict(task='T2354',phase='4.1+4.2',candidate_tso=False,default_tso=True,AF_control_NRO='13f409a83a01e48e33411825eb9066f556dca8ff1acaa027e6b9beda8733da2d',generator_candidate='f16cea2429738dcdc204a7b12e4a70030491676d',selector_delivery_sha256=sha(ROOT/'out/t2348-memory-order/delivery.json'),submit_draw_interval=cfg,expected=dict(code_chunks=465,guest_modules_synth=1,dispatch=1,switch_objects=467,thor_objects=467),profiler=False,regeneration_owner='PENDING_ORCHESTRATOR_CONFIRMATION_E1_PROPOSED',recommendation_T2349='PENDING_NOT_RECEIVED',corpus_regenerated=False,corpus_counts='PENDING; bank counts are not corpus counts',bank=dict(cases=98,ordinary=50,atomic=45,fences=3,states_per_mode=12544,status='DIRECTED_SINGLE_THREAD_ONLY'),constraints=['No relaxed game in Thor before 4.2','No SD/FTP','No duplicated regeneration','New corpus requires new manifest and compiler receipts; T2352 runtime-only replacement gate intentionally rejects corpus substitution','No authentication retry; publication pending'])
    (out/'configuration.json').write_text(json.dumps(config,indent=2)+'\n')
    print('PASS_SPACE_AF_IDENTITY_SELECTOR_ARTIFACTS; pending T2349 and generation owner')
if __name__=='__main__':main()
