#!/usr/bin/env python3
"""Inventory shared T590 inputs without compiling or choosing a renderer.
Writes only the requested inventory. Never modifies/copies the permanent corpus.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path

IMAGE_SHA='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'

def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def file_info(path):
    path=path.resolve(strict=True)
    return {'path':str(path),'size':path.stat().st_size,'sha256':digest(path)}

def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()

def inventory(args):
    adaptation=json.loads((args.qemu/'adaptation.json').read_text())
    names={p.name for p in args.permanent.glob('*.o')}
    rows={row['name']:row for row in adaptation['objects']}
    qnames={p.name for p in (args.qemu/'corpus').glob('*.o')}
    if len(names)!=466 or names!=set(rows) or names!=qnames:
        raise ValueError('Expected the identical set of 466 B1 objects')
    objects=[];changed=[]
    for name in sorted(names):
        b1=file_info(args.permanent/name);qemu=file_info(args.qemu/'corpus'/name)
        row=rows[name]
        if b1['sha256']!=row['b1_sha256'] or qemu['sha256']!=row['qemu_sha256']:
            raise ValueError('Object hash differs from T543 adaptation: '+name)
        if b1['sha256']!=qemu['sha256']:changed.append(name)
        objects.append({'name':name,'b1':b1,'qemu':qemu})
    if changed!=['code_006.o']:raise ValueError('Only code_006 may differ')
    before=(args.permanent/'code_006.o').read_bytes()
    after=(args.qemu/'corpus/code_006.o').read_bytes()
    if len(before)!=len(after):raise ValueError('code_006 size changed')
    # Independently verify the actual bytes, not only the previous JSON report.
    patched=bytearray(before)
    for offset in [315176,315440]:
        if int.from_bytes(before[offset:offset+4],'little')!=0xd53be030:
            raise ValueError('Unexpected original counter instruction')
        patched[offset:offset+4]=(0xd53be050).to_bytes(4,'little')
    if bytes(patched)!=after:raise ValueError('Changes beyond the two counter reads')
    image=file_info(args.image)
    if image['sha256']!=IMAGE_SHA:raise ValueError('Unexpected guest image')
    artifacts=args.qemu/'bench/artifacts'
    generated={}
    for rel in ['out/lift-gen','out/pd3-gen','out/codex-imports/final']:
        root=artifacts/rel
        if not root.is_dir():raise ValueError('Missing generated source directory '+str(root))
        generated[rel]=[file_info(p) for p in sorted(root.rglob('*')) if p.is_file()]
        if not generated[rel]:raise ValueError('Empty generated source directory '+str(root))
    source_files=[]
    for rel in ['renderer/switch_videocore','runtime/host','runtime/switch/source']:
        for p in sorted((args.source/rel).rglob('*')):
            if p.is_file() and p.suffix in ['.c','.cpp','.h','.hpp','.S','.sed','.patch']:
                source_files.append(file_info(p))
    upstream_files=[]
    for rel in ['src/video_core/renderer_vulkan/vk_instance.cpp','src/video_core/buffer_cache/buffer_cache.h','src/video_core/texture_cache/texture_cache.h']:
        p=args.upstream/rel
        if p.is_file():upstream_files.append(file_info(p))
    return {'schema':1,'task':'T590','backend':None,'runtime_rendering_verified':False,
            'image':image,'permanent_corpus':str(args.permanent.resolve()),
            'qemu_adaptation':file_info(args.qemu/'adaptation.json'),
            'counter_changes_verified':2,'objects':objects,
            'generated_artifacts':str(artifacts.resolve()),'generated_files':generated,
            'filelist':file_info(args.qemu/'bench/mock-build/filelist.txt'),
            'source_root':str(args.source.resolve()),'source_commit':git(args.source,'rev-parse','HEAD'),
            'source_status_at_inventory':git(args.source,'status','--short'),
            'source_files':source_files,'upstream_root':str(args.upstream.resolve()),
            'upstream_commit':git(args.upstream,'rev-parse','HEAD'),'upstream_sample_files':upstream_files,
            'compatibility_note':'CPU inputs verified; backend source/ABI compatibility and rendered image remain unverified. T543 mock binary is excluded.',
            'pending_decision':'T591: highest Switch 2 fidelity with real GPU outside WSL'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--image',type=Path,default=Path('/home/icasula/e2-t29-qemu-20261124/guest_image.bin'))
    parser.add_argument('--permanent',type=Path,default=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects'))
    parser.add_argument('--qemu',type=Path,default=Path('/home/icasula/e2-integration-me1/out/t543-qemu'))
    parser.add_argument('--source',type=Path,default=Path('/home/icasula/e2-integration-me1'))
    parser.add_argument('--upstream',type=Path,default=Path('/home/icasula/e3-t5-f952-20261123/upstream'))
    args=parser.parse_args();result=inventory(args)
    # Refuse an inventory destination inside either protected corpus.
    output=args.output.resolve()
    if output.is_relative_to(args.permanent.resolve().parent) or output.is_relative_to(args.qemu.resolve()):
        raise ValueError('Output must be outside the input banks')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x') as stream:json.dump(result,stream,indent=2)
    print(json.dumps({'objects':len(result['objects']),'counter_changes':result['counter_changes_verified'],
                      'image_sha256':result['image']['sha256'],'backend':None,'output':str(output)}))
if __name__=='__main__':main()
