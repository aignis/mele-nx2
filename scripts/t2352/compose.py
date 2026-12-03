"""F4 identity gate and link preparation. Run in WSL: baseline contains Linux-only archive paths.
Usage: python scripts/t2352/compose.py --output <new directory> [--delta delta.json]
Delta: {"base_commit": "78bc...", "targets": {"switch": [{"previous": "/...o",
"path": "/...o", "sha256": "...", "receipt": "/...json", "receipt_sha256": "..."}],
"thor": [...]}}. Only runtime replacements; no corpus/dispatch/renderer replacement.
Generated run-switch.sh/run-thor.sh are explicit local link recipes, never launched here.
"""
import argparse, hashlib, json, os, shlex
from pathlib import Path
BASE = '78bccea1a44dcc4dace7dab085b6bc7b8483690f'
ROOT = Path('V:/masseffect/me1-sw2') if os.name == 'nt' else Path('/mnt/v/masseffect/me1-sw2')
def local(s):
    return Path(str(s).replace('/mnt/v/', 'V:/').replace('/mnt/c/', 'C:/')) if os.name == 'nt' else Path(s)
def read(p): return json.loads(local(p).read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with local(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def check(p,h):
    if sha(p)!=h: raise ValueError('Identity mismatch: '+str(p))
def linux(p): return str(p).replace('V:/','/mnt/v/').replace('C:/','/mnt/c/')
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--output',required=True);a.add_argument('--delta');args=a.parse_args()
    out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
    af=ROOT/'out/t2330-af';thor=ROOT/'out/t2328-af-variant'
    expected=set(read(ROOT/'out/wt-e2-fixed/metadata/tasks/T2214/recipe.json')['expected_members'])
    manifest=read(af/'delivery-manifest.json');index=read(af/'link-index.json');sw=read(af/'link-command.json');tm=read(thor/'thor-manifest.json')
    check(af/'F3-AF-ME1.nro','13f409a83a01e48e33411825eb9066f556dca8ff1acaa027e6b9beda8733da2d')
    check(thor/'lift-host-thor-af-t2328','e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3')
    frozen={'switch':dict(index['inputs']),'thor':{x['path']:x['sha256'] for x in tm['retained_inputs']}}
    protected={}
    for target in ('switch','thor'):
        rows=manifest['targets'][target]['objects'];assert len(rows)==466 and {x['member'] for x in rows}==expected
        assert len(manifest['targets'][target]['support'])==1
        protected[target]={x['path'] for x in rows}
        # Switch dispatch is the accredited F3 soft-TLS selection, not the received object.
        dispatch=read(af/'dispatch-binding.json')['selected']['path'] if target=='switch' else manifest['targets'][target]['support'][0]['path']
        protected[target].add(dispatch)
        assert protected[target]<=frozen[target].keys()
        for p,h in frozen[target].items():check(p,h)
    for p,h in index['response_files'].items():check(p,h)
    renderer=read(ROOT/'out/wt-e2-fixed/metadata/tasks/T2330/verification.json')['renderer']
    check(ROOT/renderer['path'],renderer['sha256'])
    protected['switch'].update(p for p in frozen['switch'] if p.endswith('.a'))
    delta=read(args.delta) if args.delta else {'base_commit':BASE,'targets':{}}
    assert delta['base_commit']==BASE
    selected={};changes={}
    for target in ('switch','thor'):
        selected[target]=dict(frozen[target]);changes[target]={}
        for x in delta['targets'].get(target,[]):
            prev=x['previous'];assert prev in frozen[target] and prev not in protected[target] and prev not in changes[target]
            check(x['path'],x['sha256']);check(x['receipt'],x['receipt_sha256'])
            r=read(x['receipt']);assert r['compile_returncode']==0 and r['object']['sha256']==x['sha256']
            digest=r.copy();stored=digest.pop('receipt_digest_sha256')
            assert hashlib.sha256(json.dumps(digest,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==stored
            assert r['sources'] and all(z['sha256_before']==z['sha256_after'] for z in r['sources'])
            for z in r['sources']:check(z['local_path'],z['sha256_after'])
            changes[target][prev]=x['path'];del selected[target][prev];selected[target][x['path']]=x['sha256']
    commands={}
    lo=linux(out.resolve());wt=linux(ROOT/'out/wt-e2-fixed')
    for target,command in [('switch',sw['command']),('thor',tm['link_command'])]:
        cmd=[]
        for token in command:
            if token.startswith('@'):
                words=shlex.split(local(token[1:]).read_text());rsp=out/(target+'.rsp')
                rsp.write_text('\n'.join(shlex.quote(changes[target].get(w,w)) for w in words)+'\n',encoding='utf-8');cmd.append('@'+linux(rsp.resolve()))
            elif token.startswith('-Wl,-Map'):cmd.append('-Wl,-Map,'+lo+'/'+target+'.map')
            else:cmd.append(changes[target].get(token,token))
        cmd[cmd.index('-o')+1]=lo+'/'+target+'.elf';commands[target]=cmd
        lines=['#!/bin/sh','set -eu','cd '+shlex.quote(lo)]
        if target=='switch':
            lines += ['export '+k+'='+shlex.quote(v) for k,v in sw['env'].items()]
        # Recheck both immutable control and selected inputs immediately before and after link.
        gate='python3 '+shlex.quote(wt+'/scripts/t2352/verify_inputs.py')+' '+shlex.quote(lo+'/identity.json')
        lines += [gate,shlex.join(cmd)+' > '+target+'-link.log 2>&1',gate]
        if target=='switch':
            lines += ['python3 '+shlex.quote(wt+'/scripts/patch_replay_libgcc.py')+' switch.elf switch-nx2.elf',
                      '/opt/devkitpro/tools/bin/elf2nro switch-nx2.elf F4-ME1.nro --nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp',
                      'python3 '+shlex.quote(wt+'/scripts/check_nro.py')+' F4-ME1.nro switch-nx2.elf > check_nro.log 2>&1',
                      'python3 /mnt/v/masseffect/me1-sw2/out/t1967/tools/verify_elf.py switch-nx2.elf --json global-call-gate.json > global-call-gate.log 2>&1']
        else:
            lines += ['python3 '+shlex.quote(wt+'/scripts/t2352/finalize_thor.py')+' '+shlex.quote(lo),
                      '# E4 owns device reference; no adb/launch commands in this recipe.']
        (out/('run-'+target+'.sh')).write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    result=dict(task='T2352',base_commit=BASE,status='IDENTITY_PASS_RECIPE_READY',frozen=frozen,selected=selected,changes=changes,commands=commands,corpus_objects=466,dispatch=1,renderer=renderer,
        gates={'QEMU':'PENDING candidate stress/equivalence; reuse unchanged AF banks only for unchanged corpus; no whole-harness claim',
        'ISA':'PENDING incremental changed runtime and final ELF; review once before SD',
        'THOR2':'PENDING F4 vs exact F3-AF, 3x60s stabilized, dispersion, CPU/thread/frame, SubmitFlip/s, counters/frame',
        'provenance':'PENDING source/blob and ABI review of received runtime; historical limits retained',
        'physical':'PENDING; does not block F4 development'},device_access=False,FTP=False)
    (out/'identity.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('IDENTITY_PASS_RECIPE_READY', {t:len(v) for t,v in frozen.items()})
if __name__=='__main__':main()
