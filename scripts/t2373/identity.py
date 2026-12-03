"""T2370 live identity recipe on preserved T2328 ELF; no runtime writes."""
from pathlib import Path
import datetime, gzip, hashlib, json, re, shlex, struct, subprocess, sys, time, uuid

R = Path('V:/masseffect/me1-sw2')
O = R/'out/t2373-dynamic-identity'/('attempt-'+(sys.argv[1] if len(sys.argv)>1 else '1'))
ADB = 'C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
EXPECTED = 'e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3'
SLOTS = (8, 9, 15)
GLOBALS = (0x2747780, 0x2747808, 0x2780618)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def call(args, timeout=45):
    p = subprocess.run([ADB, '-s', 'ff1a3e43', *args], capture_output=True, text=True, timeout=timeout)
    with (O/'adb.jsonl').open('a') as f:
        f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), args=args, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))+'\n')
    assert p.returncode == 0, (args, p.returncode, p.stdout, p.stderr)
    return p.stdout.strip()

def shell(s):
    return call(['shell', s])

def capture(remote, pid, base):
    raw = []
    def memory(label, items):
        output = shell(remote+'/read '+str(pid)+' '+' '.join(f'{a:x}:{n}' for a,n in items))
        values = {int(l.split()[0],16):bytes.fromhex(l.split()[1]) for l in output.splitlines()}
        assert all(len(values[a])==n for a,n in items), (label, output)
        raw.append(dict(label=label, reads=[dict(host=hex(a), bytes=n, hex=values[a].hex()) for a,n in items]))
        (O/'raw.json').write_text(json.dumps(raw,indent=2)+'\n')
        return values
    def ptr(v):
        assert 0 < v < 0x100000000 and v % 8 == 0, ('invalid guest pointer',hex(v))
        return base+v
    def u64(b, off=0):
        return struct.unpack_from('<Q', b, off)[0]
    def threads(label):
        m=memory(label, [(0x1216f6f0+i*263744+1472,120) for i in SLOTS])
        return [dict(slot=i,fn=u64(b),arg=u64(b,8),generation=u64(b,48),state=struct.unpack_from('<i',b,56)[0],pthread=u64(b,112)) for i in SLOTS for b in [m[0x1216f6f0+i*263744+1472]]]
    before=threads('slots-before')
    assert all(x['fn']==0x16446c0 and x['state']==2 for x in before), before
    args=memory('arguments',[(ptr(x['arg']),64) for x in before])
    for x in before:
        x['runnable']=u64(args[ptr(x['arg'])],16)
    objects=memory('runnables',[(ptr(x['runnable']),64) for x in before])
    for x in before:
        x['vtable']=u64(objects[ptr(x['runnable'])])
    tables=memory('vtables',[(ptr(x['vtable']),64) for x in before])
    for x in before:
        b=tables[ptr(x['vtable'])]
        x.update(init=u64(b),run=u64(b,8),exit=u64(b,24))
        for key in ('init','run','exit'):
            ptr(x[key])
    gm=memory('globals',[(ptr(g),128) for g in GLOBALS])
    render=u64(gm[ptr(0x2747808)])
    rb=memory('global-render-runnable',[(ptr(render),64)])[ptr(render)]
    vt=u64(rb)
    vb=memory('global-render-vtable',[(ptr(vt),64)])[ptr(vt)]
    after=threads('slots-after')
    for a,b in zip(before,after):
        assert all(a[k]==b[k] for k in ('slot','fn','arg','generation','state','pthread')), (a,b)
    matches=[x['slot'] for x in before if x['runnable']==render and x['vtable']==vt and x['run']==0x8fd680]
    assert vt==0x2274ad0 and u64(vb,8)==0x8fd680 and len(matches)==1, (hex(vt),hex(u64(vb,8)),matches)
    return dict(status='PASS_DYNAMIC_RENDER_IDENTITY',slots=before,slots_after=after,render_slot=matches[0],render_runnable=hex(render),render_vtable=hex(vt),render_run=hex(u64(vb,8)),globals={hex(g):gm[ptr(g)].hex() for g in GLOBALS},scope='Live identity only; no proof of producer ownership, serialization, or weak-memory correctness.')

def main():
    O.mkdir(parents=True,exist_ok=True)
    assert not (O/'launched.json').exists(), 'Do not repeat a preserved attempt'
    prior=json.loads((R/'out/t2328-af-variant/startup-proof.json').read_text())
    local=R/'out/t2328-af-variant/lift-host-thor-af-t2328'
    assert sha(local)==EXPECTED
    executable=prior['remote']+'/'+local.name
    assert shell('sha256sum '+executable).split()[0]==EXPECTED
    # Preserved runtime preflight accepts only this prefix and a hex suffix.
    remote='/data/local/tmp/me1-t1943-'+uuid.uuid4().hex
    shell('mkdir '+remote+' && mkdir '+remote+'/savedata')
    call(['push', str(R/'out/t2273-jump-metadata/seed/268435457'),remote+'/savedata/'])
    inventory=json.loads((R/'out/t2328-af-variant/save-inventory.json').read_text())
    paths=[remote+'/savedata/'+x['relative'] for x in inventory['files']]
    hashes={l.split(maxsplit=1)[1]:l.split()[0] for l in shell('sha256sum '+' '.join(map(shlex.quote,paths))).splitlines()}
    assert all(hashes[p]==x['sha256'] for p,x in zip(paths,inventory['files']))
    for name,src in [('read',R/'out/t2021-f0/read'),('semantic-reader',R/'out/t1984-witness-v2/semantic-reader')]:
        call(['push',str(src),remote+'/'+name])
        assert shell('chmod 755 '+remote+'/'+name+' && sha256sum '+remote+'/'+name).split()[0]==sha(src)
    env=dict(prior['environment'],ME1_T1943_RUN_ROOT=remote)
    command='env -i PATH=/system/bin:/system/xbin '+' '.join(k+'='+shlex.quote(v) for k,v in env.items())+' '+executable
    script='#!/system/bin/sh\ncd '+remote+' || exit 1\nexec > runner.log 2>&1\n'+command+' > startup.log 2>&1 &\npid=$!\necho $pid > guest.pid\n(sleep 900; kill -INT $pid 2>/dev/null) &\nwatchdog=$!\nwait $pid\necho $? > returncode\nkill $watchdog 2>/dev/null\n'
    (O/'run.sh').write_bytes(script.encode())
    call(['push',str(O/'run.sh'),remote+'/run.sh'])
    launch=dict(remote=remote,elf_sha256=EXPECTED,executable=executable,environment=env,save_hashes=hashes,reader_sha256=sha(R/'out/t2021-f0/read'),semantic_reader_sha256=sha(R/'out/t1984-witness-v2/semantic-reader'))
    (O/'launched.json').write_text(json.dumps(launch,indent=2)+'\n')
    runner=subprocess.Popen([ADB,'-s','ff1a3e43','shell','sh '+remote+'/run.sh'],stdout=(O/'runner.stdout').open('w'),stderr=(O/'runner.stderr').open('w'))
    pid=None
    result=dict(status='FAIL_CAPTURE',remote=remote,elf_sha256=EXPECTED)
    try:
        deadline=time.monotonic()+800
        while time.monotonic()<deadline:
            text=shell('test ! -f '+remote+'/guest.pid || cat '+remote+'/guest.pid')
            if text:
                pid=int(text)
                break
            time.sleep(1)
        assert pid
        base=None
        while time.monotonic()<deadline:
            assert runner.poll() is None, 'Guest exited before arena mapping'
            log=shell('head -c 10000 '+remote+'/startup.log')
            match=re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+) size=(0x[0-9a-f]+)',log)
            if match:
                base=int(match[1],16)
                assert int(match[2],16)==0x100000000
                (O/'arena-log.txt').write_text(log)
                break
            time.sleep(2)
        assert base
        witness=None
        while time.monotonic()<deadline:
            # Reader returns nonzero until the typed Normandy state exists.
            text=shell(remote+'/semantic-reader '+str(pid)+' '+hex(base)+'; echo READER_RC=$?')
            with (O/'witness.jsonl').open('a') as f:
                f.write(json.dumps(dict(elapsed_deadline=deadline-time.monotonic(),output=text))+'\n')
            if text.endswith('READER_RC=0'):
                witness=json.loads(text.rsplit('READER_RC=',1)[0])
                assert witness['status']=='PASS_TYPED_RESTORATION' and witness['logical_map']=='MapNOR01'
                print('NORMANDY; stabilizing 30s',flush=True)
                time.sleep(30)
                break
            assert runner.poll() is None, 'Guest exited before Normandy'
            print('waiting for typed Normandy',flush=True)
            time.sleep(5)
        assert witness, 'Typed Normandy timeout'
        stable=shell(remote+'/semantic-reader '+str(pid)+' '+hex(base))
        stable=json.loads(stable)
        assert stable['transform_hex']==witness['transform_hex']
        result.update(capture(remote,pid,base),pid=pid,arena=hex(base),witness_before=witness,witness_after=stable)
    except Exception as e:
        result['error']=repr(e)
        raise
    finally:
        if pid:
            shell('kill -INT '+str(pid)+' 2>/dev/null || true')
        try:
            runner.wait(timeout=45)
        except subprocess.TimeoutExpired:
            result['stop_error']='Runner did not exit within 45s after SIGINT'
            stopped=shell('test ! -d /proc/'+str(pid)+' && cat '+remote+'/returncode')
            result['guest_stop_returncode']=int(stopped)
            # Only the local adb transport may remain due to inherited watchdog FDs.
            runner.terminate()
            runner.wait(timeout=10)
        shell('gzip -c '+remote+'/startup.log > '+remote+'/startup.log.gz')
        remote_hash=shell('sha256sum '+remote+'/startup.log.gz').split()[0]
        call(['pull',remote+'/startup.log.gz',str(O/'startup.log.gz')])
        assert sha(O/'startup.log.gz')==remote_hash
        result.update(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),raw_sha256=sha(O/'raw.json') if (O/'raw.json').exists() else None)
        (O/'result.json').write_text(json.dumps(result,indent=2)+'\n')
        print(result['status'],result.get('error',''),flush=True)

if __name__=='__main__':
    main()
