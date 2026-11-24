#!/usr/bin/env python3
"""Own functional tests over 40e14f6d, reusing the E1 ABI-closed host bank read-only.

Rebuilds every known consumer of changed overlay headers and every changed generated
TU. Never repacks or edits the baseline archives. No renderer/NRO deployment.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

PROJECT = Path(__file__).resolve().parents[1]
BASE = Path.home() / 'e1-gc-link-closed-final-20261124'
BUILD = Path.home() / 'e3-t5-f952-20261123/build'
PIN = 'f95e90ffbe07147a04d38e1ec4fc01a4ffddba85759325837a031614c2f3a013'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text())

def save(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + '\n')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--run-only', action='store_true')
    args = parser.parse_args()
    root = args.output.resolve()
    assert root.is_relative_to(Path.home()) and root != BASE
    if not args.resume and not args.run_only:
        root.mkdir(exist_ok=False)
    env = dict(os.environ, T8_OVERLAY_ROOT=str(root),
               T8_DRAIN_OVERLAY_INPUT=str(PROJECT / 'scripts/t8_drain_overlay.py'),
               T8_DRAIN_LIBRARY=str(Path.home() / 'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a'))
    commands = []
    def run(cmd, name, cwd=BUILD, extra=None, expected=0, timeout=300):
        merged = dict(env, **(extra or {}))
        result = subprocess.run([str(x) for x in cmd], cwd=cwd, env=merged,
                                capture_output=True, text=True, timeout=timeout)
        (root / (name + '.log')).write_text(result.stdout + result.stderr)
        commands.append({'command': [str(x) for x in cmd], 'cwd':str(cwd),
                         'environment': extra or {}, 'exit':result.returncode,
                         'expected_exit':expected, 'log':name + '.log'})
        save(root/'commands.json', commands)
        if result.returncode != expected:
            raise RuntimeError(f'{name}: exit={result.returncode}, expected={expected}; see log')
        return result.stdout + result.stderr

    assert sha(BASE/'native/t8-gc-g3-unique-buffer') == PIN
    # Pin all baseline inputs against its existing closed-map evidence, not only ELF.
    pinned_direct = []
    for row in load(BASE/'all-link-inputs.json'):
        if '(' in row['map_identity']:
            continue
        path = Path(row['map_identity'])
        if not path.is_absolute(): path = BUILD/path
        digest = sha(path)
        assert digest == row['linked_sha256'], str(path)
        pinned_direct.append({'path':str(path), 'sha256':digest})
    pinned_archives = []
    for row in load(BASE/'archive-provenance-final.json').values():
        digest = sha(row['packed'])
        assert digest == row['packed_sha256'], row['packed']
        pinned_archives.append({'path':row['packed'], 'sha256':digest})
    save(root/'baseline-input-recheck.json', {'pass':True,
         'direct_objects':pinned_direct, 'archives':pinned_archives})
    assert load(BASE/'closed-link-results.json')['pass']
    if not args.run_only:
        run([sys.executable,PROJECT/'scripts/t8_prepare_overlay.py'],'overlay',PROJECT)
        (root/'include/sdl_window.h').unlink()
        spec=importlib.util.spec_from_file_location('g4',PROJECT/'scripts/t8_gc_g4_overlay.py')
        g4=importlib.util.module_from_spec(spec);spec.loader.exec_module(g4)
        raster=root/'src/video_core/renderer_vulkan/vk_rasterizer.cpp'
        before=raster.read_text()
        pre,cond,branch,original=g4._unwrap(before)
        assert cond == '#if defined(__SWITCH__)'
        assert branch.count('if (prepare_depth == 0)') == 1
        entry=(PROJECT/'tests/t8_gc_prepare_entry.inc').read_text()
        raster.write_text(g4._rewrap(pre,cond+' || defined(T8_GC_PREPARE_TEST)',branch+entry+'\n',original))
        # Source provenance for the exact, unmodified real guard and OnSubmit.
        guard=branch[branch.index('u32 prepare_depth = 0;'):branch.index('static Shader::PushData')]
        onsubmit=branch[branch.index('void Rasterizer::OnSubmit()'):branch.index('bool Rasterizer::BindResources')]
        save(root/'prepare-source-provenance.json',{
            'guard_sha256':hashlib.sha256(guard.encode()).hexdigest(),
            'onsubmit_sha256':hashlib.sha256(onsubmit.encode()).hexdigest(),
            'body_edits':False,'test_seam':'wrapper condition + appended entry + host identity GuestCast adapter',
            'original_wrapper':cond,'test_wrapper':cond+' || defined(T8_GC_PREPARE_TEST)'})
        changed_headers=[];changed_sources=[];same=[]
        for directory,changed in [('include',changed_headers),('src',changed_sources)]:
            for path in sorted((root/directory).rglob('*')):
                if not path.is_file():continue
                old=BASE/path.relative_to(root)
                if old.exists() and old.read_bytes()==path.read_bytes():same.append(str(path.relative_to(root)))
                else:changed.append(str(path.relative_to(root)))
        old_headers={str(BASE/path) for path in changed_headers}
        closure=load(BASE/'dependency-closure-normalized.json')
        affected={row['relative'] for row in closure
                  if old_headers.intersection(row['overlay_dependencies'])}
        affected.update(path.removeprefix('src/') for path in changed_sources)
        baseline_jobs=load(BASE/'compile-jobs.json')
        job_by_label={label:(cmd,out) for label,cmd,out in baseline_jobs}
        assert affected <= job_by_label.keys(), sorted(affected-job_by_label.keys())
        baseline_link=load(BASE/'link-command.json')['command']
        assert all(job_by_label[label][1] in baseline_link for label in affected), 'affected archive member needs rebuild'
        (root/'native/objects').mkdir(parents=True,exist_ok=True)
        shutil.copytree(BASE/'native/src',root/'native/src',dirs_exist_ok=True)
        jobs=[];replacements={}
        def adapted(label,cmd,oldout):
            newcmd=[x.replace(str(BASE),str(root)) for x in cmd]
            newcmd.insert(1,'-DT8_GC_PREVENTIVE')
            output=root/'native/objects'/(label.replace('/','__')+'.o')
            newcmd[newcmd.index('-o')+1]=str(output)
            if label=='video_core/renderer_vulkan/vk_rasterizer.cpp':
                newcmd[1:1]=['-DT8_GC_PREPARE_TEST','-include',str(PROJECT/'tests/t8_gc_host_guestcast.h')]
            jobs.append((label,newcmd,str(output)))
            replacements[oldout]=str(output)
        for label in sorted(affected):
            cmd,oldout=job_by_label[label]; adapted(label,cmd,oldout)
        for row in load(BASE/'custom-origins.json'):
            if row['output'].endswith(('backend.o','readback.o')):
                adapted(Path(row['source']).name,row['command'],row['output'])
            elif row['output'].endswith('g3test.o'):
                cmd=list(row['command'])
                cmd[cmd.index(row['source'])]=str(PROJECT/'tests/t8_gc_functional_regressions.cpp')
                adapted('functional-test',cmd,row['output'])
        header_digest=hashlib.sha256(b''.join(p.read_bytes() for p in sorted((root/'include').rglob('*')) if p.is_file())).hexdigest()
        def compile_job(job):
            label,cmd,out=job
            source=cmd[max(i for i, item in enumerate(cmd) if item == '-c')+1]
            digest=hashlib.sha256((json.dumps(cmd)+header_digest+sha(source)+sha(PROJECT/'tests/t8_gc_host_guestcast.h')).encode()).hexdigest()
            stamp=Path(out+'.sha')
            if args.resume and Path(out).exists() and stamp.exists() and stamp.read_text()==digest:
                return {'label':label,'exit':0,'cached':True,'command':cmd,'sha256':sha(out)}
            result=subprocess.run(cmd,cwd=BUILD,env=env,capture_output=True,text=True)
            (root/('compile-'+label.replace('/','__')+'.log')).write_text(result.stdout+result.stderr)
            if result.returncode==0:stamp.write_text(digest)
            return {'label':label,'exit':result.returncode,'cached':False,'command':cmd,
                    'sha256':sha(out) if result.returncode==0 else None}
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(compile_job,jobs))
        save(root/'compile-results.json',results)
        assert all(row['exit']==0 for row in results), [r['label'] for r in results if r['exit']]
        save(root/'delta-closure.json',{'baseline_elf_sha256':PIN,'baseline_proof':str(BASE/'closed-link-results.json'),
              'changed_headers':changed_headers,'changed_sources':changed_sources,
              'identical_generated_files':same,'affected_labels':sorted(affected),
              'custom_objects_recompiled':['backend','readback','functional-test']})
        link=[replacements.get(item,item) for item in baseline_link]
        link[link.index('-o')+1]=str(root/'native/positive')
        link=[item.replace(str(BASE),str(root)) if item.startswith(('-Wl,-Map=','-Wl,--dependency-file=')) else item for item in link]
        run(link,'link-positive')
        save(root/'positive-link-command.json',link)
        # Negative 1: remove ONLY image_overlap from the real preventive condition.
        buf=root/'src/video_core/buffer_cache/buffer_cache.cpp'
        text=buf.read_text();anchor='buffer.dma_exposed || image_overlap)'
        assert text.count(anchor)==1
        negative_buf=root/'negative-buffer.cpp'
        negative_buf.write_text(text.replace(anchor,'buffer.dma_exposed)',1))
        # Negative 2: bypass ONLY the depth predicate; keep real guards and OnSubmit.
        negative_raster=root/'negative-rasterizer.cpp'
        text=raster.read_text();assert text.count('if (prepare_depth == 0)')==1
        negative_raster.write_text(text.replace('if (prepare_depth == 0)','if (true)',1))
        for label,source,name in [('video_core/buffer_cache/buffer_cache.cpp',negative_buf,'no-image-filter'),
                                  ('video_core/renderer_vulkan/vk_rasterizer.cpp',negative_raster,'no-prepare-gate')]:
            _,cmd,posout=next(job for job in jobs if job[0]==label)
            cmd=list(cmd);cmd[cmd.index('-c')+1]=str(source)
            negout=root/'native'/(name+'.o');cmd[cmd.index('-o')+1]=str(negout)
            run(cmd,'compile-'+name)
            neg_link=[str(negout) if item==posout else item for item in link]
            neg_link[neg_link.index('-o')+1]=str(root/'native'/name)
            neg_link=[item.replace('g3-link.map',name+'.map').replace('final-link.d',name+'.d') for item in neg_link]
            run(neg_link,'link-'+name)
    layer=Path.home()/'e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr'
    records=[]
    for binary,mode,expected,marker in [('positive','texture',0,'T8_TEXTURE_FUNCTIONAL_PASS'),
            ('no-image-filter','texture',1,'GPU-modified image must conserve overlapping buffer'),
            ('positive','prepare',0,'T8_PREPARE_FUNCTIONAL_PASS'),
            ('no-prepare-gate','prepare',1,'GC must skip nested preparation and execute at zero')]:
        name=binary+'-'+mode;run_dir=root/'run'/name
        (run_dir/'user-data').mkdir(parents=True,exist_ok=True)
        extra={'VK_INSTANCE_LAYERS':'VK_LAYER_KHRONOS_validation',
               'VK_LAYER_PATH':str(layer/'share/vulkan/explicit_layer.d'),
               'LD_LIBRARY_PATH':str(layer/'lib/x86_64-linux-gnu')+':'+os.environ.get('LD_LIBRARY_PATH',''),
               'XDG_DATA_HOME':str(run_dir/'user-data'),'SDL_AUDIO_DRIVER':'dummy',
               'SDL_VIDEODRIVER':'x11','LP_NUM_THREADS':'1','T8_FORCE_BUFFER_GC':'1'}
        text=run(['xvfb-run','-a','-e',run_dir/'xvfb.log','-s',
                  '-screen 0 1280x720x24 -extension GLX',root/'native'/binary,mode],
                  'run-'+name,run_dir,extra,expected)
        assert marker in text, name+' did not reach intended assertion'
        import re
        vuids=sorted(set(re.findall(r'VUID-[A-Za-z0-9-]+',text)))
        new=[v for v in vuids if v!='VUID-VkDeviceCreateInfo-pNext-pNext']
        assert not new, (name,new)
        records.append({'binary':binary,'mode':mode,'exit':expected,'marker':marker,
                        'validation_vuids':vuids,'new_validation_vuids':new,
                        'binary_sha256':sha(root/'native'/binary)})
    save(root/'results.json',{'pass':True,'runs':records,
         'scope':'host Vulkan with production TextureCache and real Switch guard/OnSubmit via test-only seam; no Switch hardware run'})
    print(json.dumps(records,indent=2))

if __name__=='__main__':main()
