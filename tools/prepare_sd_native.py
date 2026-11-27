"""Native Windows dump stages and isolated WSL NRO54 relink for T583.

The approved image has prebound imports and 6584 bytes of synthetic tail.
Identity requires the complete canonical hash AND comparison of every mapped
byte outside import slots to the sealed B1 image. We ship the original sealed
runtime image, never replace it silently with imagepack's unbound image.
"""
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import struct
import sys
import tarfile
import uuid
from prepare_sd import Job, Blocked, Cancelled, require, ROOT, RESOURCE, RECEIPT, SHADERS

CANONICAL_SHA='735d4061e282ed0eec2fec9b24ec4080550ec9b888b7c0ab7c874a4d8715999a'
BANK_SHA='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'

def source_state(job,root):
    if os.name=='nt':
        info=json.loads((root/'source.json').read_text())
        require(info['clean'] and info['remote_verified'],'Exportación sin publicación verificada')
        for name,expected in info['files'].items():
            require(job.digest(root/name)==expected,'Código entregado distinto del commit: '+name)
        return info
    revision=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    require(not subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True),'Backend con cambios sin commit')
    remote=subprocess.check_output(['git','-C',str(root),'ls-remote','origin','refs/heads/e2/t583-prepare-gui'],text=True).split()[0]
    require(remote==revision,'Backend no coincide con versión publicada')
    return {'revision':revision,'clean':True,'remote_verified':True,
      'files':{str(f.relative_to(root)):job.digest(f) for f in [root/'tools/prepare_sd.py',Path(__file__),root/'scripts/prepare-sd.cmd']}}

def identify(job, stage):
    require(job.digest(stage/'canonical.elf')==CANONICAL_SHA,'Edición no soportada: ELF canónico distinto de ME1 CUSA19500 A0100')
    manifest=json.loads((stage/'guest/manifest.json').read_text())
    bank=Path(job.profile['resources'])/'out/t579-qemu/bench/guest_image.bin'
    require(job.digest(bank)==BANK_SHA,'Imagen B1 alterada')
    original=bank.read_bytes();unbound=(stage/'guest/image.bin').read_bytes()
    require(len(original)==41426944 and len(unbound)==41420360,'Tamaño de imagen incompatible')
    mask=bytearray(len(unbound))
    for entry in manifest['imports']:
        at=entry['vaddr'];require(0<=at<=len(unbound)-8,'Import fuera de imagen')
        mask[at:at+8]=b'\1'*8
    differences=0
    for offset,(a,b) in enumerate(zip(original,unbound)):
        if offset%1048576==0:job.check()
        if a!=b:
            require(mask[offset],f'B1 no corresponde al ejecutable: diferencia fuera de import en {offset:#x}')
            differences+=1
    require(differences==13673,'Transformación de imports no acreditada')
    return bank,{'canonical_sha256':CANONICAL_SHA,'b1_image_sha256':BANK_SHA,
      'different_import_bytes':differences,'synthetic_tail_bytes':len(original)-len(unbound),
      'comparison':'All mapped bytes identical outside verified pending import slots; complete canonical hash pinned; sealed B1 image retained'}

def verify_linked_filelist(elf, index):
    nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',str(elf)],text=True)
    symbols={line.split()[-1]:int(line.split()[0],16) for line in nm.splitlines() if len(line.split())==3 and line.split()[-1] in {'filelist_start','filelist_end'}}
    require(len(symbols)==2,'Faltan símbolos filelist en ELF')
    start,end=symbols['filelist_start'],symbols['filelist_end'];data=elf.read_bytes()
    phoff=struct.unpack_from('<Q',data,32)[0];size,count=struct.unpack_from('<HH',data,54)
    for i in range(count):
        kind,flags,offset,va,pa,fs,ms,alignment=struct.unpack_from('<IIQQQQQQ',data,phoff+i*size)
        if kind==1 and va<=start<=end<=va+fs:
            require(data[offset+start-va:offset+end-va]==index.read_bytes(),'ELF contiene un filelist distinto del dump')
            return
    raise Blocked('Filelist fuera de segmentos ELF')

def relink(job, stage, resources=None, receipt=None):
    stage=Path(stage).resolve();job.cancel_file=stage/'cancel.request'
    resources=job.profile['resources'];receipt=job.profile['receipt']
    source=source_state(job,ROOT)
    seal=job.validate_resources(receipt)
    require(not subprocess.check_output(['git','-C',str(ROOT),'diff',seal['source_commit'],'HEAD','--','runtime','renderer'],text=True), 'Runtime distinto de NRO54: receta necesita acreditación nueva')
    bank,identity=identify(job,stage)
    # Build only under /home, never in the mounted dump or a candidate tree.
    require(shutil.disk_usage(job.profile['work_root']).free>=3*1024**3,'Espacio WSL insuficiente: se requieren 3 GiB para enlace y auditoría')
    for tool in ['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','/opt/devkitpro/tools/bin/elf2nro']:
        require(Path(tool).is_file(),'Falta dependencia WSL: '+tool)
    require(shutil.which('make'),'make no disponible en WSL')
    work=Path(job.profile['work_root'])/('t583-link-'+uuid.uuid4().hex);work.mkdir()
    job.say('WSL build aislado: '+str(work));src=work/'src';src.mkdir()
    archive=work/'source.tar'
    revision=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
    job.run(['git','-C',str(ROOT),'archive','--format=tar','--output',archive,revision],ROOT)
    with tarfile.open(archive) as tar:tar.extractall(src,filter='data')
    r=Path(resources)
    for name in ['out/lift-gen','out/pd3-gen','out/codex-imports/final']:
        shutil.copytree(r/name,src/name)
    lib=r/'out/nro54-library/libshadps4_videocore_sw2.a'
    require(job.digest(lib)==seal['library']['sha256'],'Biblioteca VideoCore alterada')
    target='T583-prepared-ME1';build=src/'runtime/switch'/('build-'+target);build.mkdir()
    shutil.copyfile(stage/'filelist.txt',build/'filelist.txt')
    env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',MALLOC_ARENA_MAX='2')
    env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
    cmd=['make','-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+target,
      'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1',
      'DEFINES=-DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB='+str(lib),
      'SWITCH_CORPUS_RSP='+job.profile['corpus_rsp']]
    # Environment is local to this process; the backend owns no GUI thread.
    previous=os.environ.copy()
    try:
        os.environ.update(env);job.run(cmd,src/'runtime/switch')
    finally:os.environ.clear();os.environ.update(previous)
    nro=src/'dist'/(target+'.nro');elf=build/(target+'-nx2.elf')
    header=nro.read_bytes()[:0x60];build_id=header[0x40:0x50].hex()
    verify_linked_filelist(elf,stage/'filelist.txt')
    job.run([sys.executable,src/'scripts/check_nro.py',lib,elf,nro,'--expected-build-id',build_id],src)
    job.run([sys.executable,src/'scripts/t149_check_run_logs.py','--elf',elf],src)
    job.run([sys.executable,src/'scripts/e2_audit_09_isa.py',elf,work/'isa.json'],src)
    isa=json.loads((work/'isa.json').read_text());require(not isa['prohibited'],'ISA prohibida')
    # Repeat accepted B1 CPU/runtime bank; physical GPU is outside this gate.
    q=Path(resources)/'out/t579-qemu';meta=json.loads((q/'gate-build.json').read_text())
    require(job.digest(Path(meta['binary']))==meta['binary_sha256'],'Banco QEMU alterado')
    job.run([sys.executable,src/'tests/t344_nro33/qemu_first_flips.py','--build',q/'gate-build.json',
      '--out',work/'qemu','--seeds','101','--cpus',','.join(map(str,sorted(os.sched_getaffinity(0))[:6])),
      '--native-threads','--variant','T583','--owner','E2 T583','--budget','1400'],src)
    require(json.loads((work/'qemu/summary.json').read_text())['status']=='PASS','QEMU falló')
    job.check();(stage/'linked').mkdir()
    shutil.copyfile(nro,stage/'linked'/nro.name);shutil.copyfile(bank,stage/'guest_image.runtime.bin')
    result={'status':'linked_verified','identity':identity,'work':str(work),'build_id':build_id,
      'nro_name':nro.name,'nro_sha256':job.digest(nro),'filelist_sha256':job.digest(build/'filelist.txt'),
      'checks':['exact_embedded_filelist','check_nro','run-link','ISA'],
      'separate_qemu_bank':{'generated_nro_executed':False,'binary':meta['binary'],'binary_sha256':meta['binary_sha256'],'image_sha256':meta['image_sha256'],'summary':json.loads((work/'qemu/summary.json').read_text())},
      'source_state':source,'link_command':cmd,'link_cwd':str(src/'runtime/switch'),'link_environment':{k:env[k] for k in ['DEVKITPRO','DEVKITA64','PATH','MALLOC_ARENA_MAX']},
      'elf_sha256':job.digest(elf),'source_archive_sha256':job.digest(archive),
      'inputs':{str(f):job.digest(f) for f in [lib,Path(job.profile['corpus_rsp']),Path(receipt),stage/'filelist.txt',stage/'canonical.elf']},
      'generated_tables':{str(f.relative_to(src)):job.digest(f) for folder in ['out/lift-gen','out/pd3-gen','out/codex-imports/final'] for f in (src/folder).rglob('*') if f.is_file()},
      'qemu_scope':'Retained sealed CPU/runtime bank; regenerated filelist checked at link, physical GPU not tested',
      'preparer_sha256':job.digest(Path(__file__)),
      'source_commit':revision}
    (stage/'linked.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

def prepare_windows(job,dump,destination,resources,go,receipt):
    dump=Path(dump).resolve();destination=Path(destination).resolve()
    require(dump.is_dir() and (dump/'ME1').is_dir(),'Seleccionar raíz del dump con ME1')
    require(not destination.exists(),'Destino debe ser nuevo')
    require(destination.parent.is_dir(),'Padre de destino inexistente')
    require(not destination.is_relative_to(dump) and not dump.is_relative_to(destination),'Destino solapado con dump')
    require(not any((a/'.git').exists() for a in [destination.parent,*destination.parent.parents]),'Staging debe quedar fuera de repositorios')
    require(not any('cache' in s.lower() or s.startswith('nro-staging') for s in destination.parts),'Destino protegido')
    preparer_state=source_state(job,ROOT)
    job.stage=destination.parent/('.prepare-'+uuid.uuid4().hex);job.stage.mkdir()
    job.log=(job.stage/'prepare.log').open('w',encoding='utf-8')
    job.env=dict(os.environ,GOCACHE=str(job.stage/'go-cache'),GOMODCACHE=str(job.stage/'go-modcache'))
    report={'preparer':preparer_state,'configuration':job.profile,'status':'in_progress','shaders':SHADERS,'files':{},'stages':{}}
    try:
        job.say(SHADERS);job.check()
        exe=dump/'ME1/LTCG-BioGame.elf';require(exe.is_file() and not exe.is_symlink(),'Falta ME1/LTCG-BioGame.elf; eboot raíz es launcher')
        files=[]
        for f in sorted((dump/'ME1').rglob('*')):
            job.check();require(not f.is_symlink(),'Enlaces no permitidos en dump')
            if f.is_file():
                rel=f.relative_to(dump/'ME1')
                if any(s.lower() in {'me2','me3','vkpc.bin','t8-cache','launcher','eboot.bin'} for s in rel.parts):continue
                files.append((f,rel))
        require(files,'ME1 vacío');required=sum(f.stat().st_size for f,_ in files)+1024**3
        require(shutil.disk_usage(destination.parent).free>=required,'Espacio insuficiente para SD y temporales')
        require(shutil.which(go),'Go Windows no disponible')
        report['executable']=str(exe);report['executable_sha256']=job.digest(exe)
        job.say('1/6 Extracción Windows de ME1 (launcher excluido)')
        with exe.open('rb') as f:magic=f.read(4)
        if magic==b'\x7fELF':job.copy(exe,job.stage/'canonical.elf')
        else:job.run([sys.executable,ROOT/'tools/extract_self.py',exe,job.stage/'canonical.elf','--json'],ROOT)
        require(job.digest(job.stage/'canonical.elf')==CANONICAL_SHA,'Edición no soportada; lift/B1 bloqueados')
        job.say('2/6 Imagepack y verificación independiente Windows')
        job.run([go,'run','./cmd/imagepack','-out',job.stage/'guest',job.stage/'canonical.elf'],ROOT/'loader')
        job.run([sys.executable,ROOT/'tools/verify_guest_package.py',job.stage/'canonical.elf',job.stage/'guest','--report',job.stage/'verification.json'],ROOT)
        job.run([sys.executable,ROOT/'tools/gen_filelist.py',dump/'ME1',job.stage/'filelist.txt'],ROOT)
        report['stages']['windows']='verified';job.say('3/6 Recursos B1 y enlace WSL con filelist real')
        # Forward slashes avoid WSL command line backslash parsing; check actual mount.
        (job.stage/'profile.json').write_text(json.dumps(job.profile,indent=2)+'\n',encoding='utf-8')
        linux_stage=subprocess.check_output(['wsl','-d','Ubuntu','--','wslpath','-a',job.stage.as_posix()],text=True).strip()
        job.run(['wsl','-d','Ubuntu','--','python3',str(PurePosixPath(job.backend).with_name('prepare_sd_native.py')),'--link-stage',linux_stage,'--resources',resources,'--config',linux_stage+'/profile.json'],ROOT)
        result=json.loads((job.stage/'linked.json').read_text());require(result['status']=='linked_verified','Enlace no verificado')
        require(result['source_state']['revision']==preparer_state['revision'],'Preparador Windows y backend no comparten commit')
        require(job.digest(job.stage/'linked'/result['nro_name'])==result['nro_sha256'],'NRO recibido alterado')
        report['link']=result;job.say('4/6 Copiando paquete SD aislado')
        pairs=[(job.stage/'linked'/result['nro_name'],Path('switch')/result['nro_name']),
          (job.stage/'guest_image.runtime.bin',Path('me1/guest_image.bin'))]+[(f,Path('me1/ME1')/rel) for f,rel in files]
        for i,(src,rel) in enumerate(pairs):
            report['files'][rel.as_posix()]={'sha256':job.copy(src,job.stage/'sd'/rel),'bytes':src.stat().st_size}
            if i%50==0:job.say(f'Copiados {i+1}/{len(pairs)} archivos')
        job.check();report['commands_sha256']=job.digest(job.stage/'commands.jsonl');report['configuration_sha256']=job.digest(job.stage/'profile.json');report['status']='complete_package_generated';job.finish(report);job.stage.rename(destination)
        job.say('6/6 Paquete completo generado: '+str(destination));return destination
    except BaseException as exc:
        report['status']='cancelled' if isinstance(exc,Cancelled) else 'blocked';report['error']=str(exc)
        job.say(report['status']+': '+str(exc));job.finish(report);raise

if __name__=='__main__':
    import argparse,signal
    from prepare_sd import load_profile
    ap=argparse.ArgumentParser();ap.add_argument('--link-stage',required=True);ap.add_argument('--resources');ap.add_argument('--config',required=True);a=ap.parse_args()
    job=Job(lambda s:print(s,flush=True));job.profile=load_profile(a.config);job.stage=Path(a.link_stage).resolve()
    require(job.stage.is_dir(),'Staging no montado en WSL');job.cancel_file=job.stage/'cancel.request'
    signal.signal(signal.SIGTERM,lambda *_:job.cancel.set())
    try:relink(job,job.stage)
    except (Blocked,Cancelled,OSError,ValueError) as exc:print('BLOQUEADO:',exc,flush=True);sys.exit(2)
