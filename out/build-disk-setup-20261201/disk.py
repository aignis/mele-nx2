import os, sys, json, subprocess as sp, re, base64, pwd
SIZE = 149999845376
def need(ok, msg):
    if not ok: raise SystemExit(msg)
def run(*a): return sp.check_output(a, text=True).strip()
def disks(): return json.loads(run('lsblk','-b','-J','-p','-o','NAME,TYPE,SIZE,FSTYPE,MOUNTPOINT,MAJ:MIN'))['blockdevices']
def target():
    need(not os.path.islink('/build'), 'Symlink /build')
    if not os.path.exists('/build'): os.mkdir('/build', 0)
    need(os.path.isdir('/build') and sp.run(['mountpoint','-q','/build']).returncode == 1, '/build mounted or invalid')
    need(not os.listdir('/build'), 'Underlying /build not empty')
    os.chown('/build',0,0); os.chmod('/build',0)
def candidate(encoded):
    before=json.loads(base64.b64decode(encoded)); after=disks()
    need(all(b in after for b in before), 'Existing inventory changed')
    new=[d for d in after if d not in before]
    need(len(new)==1, 'Expected exactly one new disk')
    d=new[0]; dev=d['name']
    need(d['type']=='disk' and int(d['size'])==SIZE and not d.get('children') and not d.get('fstype') and not d.get('mountpoint'), 'Wrong size/type or nonempty disk')
    need(not os.listdir('/sys/class/block/'+os.path.basename(dev)+'/holders'), 'Device has holders')
    sig=json.loads(run('wipefs','--no-act','--json',dev)).get('signatures',[])
    need(not sig, 'Existing signatures')
    need(sp.run(['findmnt','-rn','--source',dev],stdout=sp.DEVNULL).returncode==1, 'Device mounted or check failed')
    return {'device':dev,'bytes':int(d['size']),'majmin':d['maj:min'],'signatures':sig,'children':[], 'fstype':d.get('fstype'), 'mountpoint':d.get('mountpoint'),'holders':[]}
def verify(uuid):
    need(not os.path.islink('/build'), 'Symlink /build')
    rows=json.loads(run('findmnt','-J','-M','/build','-o','TARGET,UUID,FSTYPE,OPTIONS'))['filesystems']
    need(len(rows)==1,'Ambiguous mount'); f=rows[0]
    need(f['target']=='/build' and f['uuid']==uuid and f['fstype']=='ext4','Mount UUID/type mismatch')
    need({'rw','nodev','nosuid'} <= set(f['options'].split(',')), 'Unsafe mount options')
mode=sys.argv[1]
if mode!='produce': need(os.geteuid()==0,'Root required')
if mode=='snapshot': print(json.dumps(disks()))
elif mode=='inspect': print(json.dumps(candidate(sys.argv[2])))
elif mode=='format':
    actual=candidate(sys.argv[2]); expected=json.loads(base64.b64decode(sys.argv[3]))
    need(actual==expected, 'Candidate changed after confirmation')
    need(base64.b64decode(sys.argv[4]).decode()=='FORMAT '+actual['device']+' '+str(SIZE), 'Written confirmation mismatch')
    target()
    sp.run(['mkfs.ext4','-q','-L','me1-build',actual['device']],check=True,stdout=sys.stderr)
    print(run('blkid','-s','UUID','-o','value',actual['device']))
elif mode=='mount':
    uuid=sys.argv[2]; need(bool(re.fullmatch('[0-9a-fA-F-]{36}',uuid)), 'Invalid UUID')
    devices=run('blkid','-t','UUID='+uuid,'-o','device').splitlines()
    need(len(devices)==1,'UUID absent or ambiguous'); dev=devices[0]
    need(run('blkid','-s','TYPE','-o','value',dev)=='ext4' and int(run('blockdev','--getsize64',dev))==SIZE,'Wrong type/size')
    if sp.run(['mountpoint','-q','/build']).returncode==0: verify(uuid)
    else:
        need(sp.run(['findmnt','-rn','--source',dev],stdout=sp.DEVNULL).returncode==1,'Mounted elsewhere')
        target(); sp.run(['mount','-t','ext4','-o','nodev,nosuid',dev,'/build'],check=True); verify(uuid)
    u=pwd.getpwnam('icasula'); os.chown('/build',u.pw_uid,u.pw_gid); os.chmod('/build',0o755)
    print('Mounted /build UUID='+uuid)
elif mode=='produce':
    need(os.geteuid()!=0 and pwd.getpwuid(os.geteuid()).pw_name=='icasula','Producer must be icasula, never root')
    uuid,task=sys.argv[2:4]; verify(uuid)
    need(bool(re.fullmatch('t[0-9]+(?:-[a-z0-9-]+)?',task)),'Invalid task')
    sp.run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; foreach ($d in 'C','V') { if ((Get-PSDrive $d).Free -lt 40000000000) { exit 73 } }; exit 0"],check=True)
    base='/build/'+task
    need(not os.path.lexists(base) or (not os.path.islink(base) and os.path.isdir(base)), 'Unsafe task path')
    os.makedirs(base,exist_ok=True); need(os.path.realpath(base)==base,'Escaped /build')
    env=os.environ.copy()
    for key,leaf in {'TMPDIR':'tmp','TMP':'tmp','TEMP':'tmp','XDG_CACHE_HOME':'cache','CCACHE_DIR':'ccache','SCCACHE_DIR':'sccache','CARGO_HOME':'cargo','CARGO_TARGET_DIR':'target','GRADLE_USER_HOME':'gradle'}.items():
        dest=base+'/'+leaf
        need(not os.path.lexists(dest) or (not os.path.islink(dest) and os.path.isdir(dest)),'Unsafe cache path')
        os.makedirs(dest,exist_ok=True); env[key]=dest
    env['BUILD_DIR']=base; os.chdir(base)
    need(len(sys.argv)>4,'Missing command'); os.execvpe(sys.argv[4],sys.argv[4:],env)
else: raise SystemExit('Unknown mode')
