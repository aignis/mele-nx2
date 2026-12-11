"""Assess shadPS4 #5112 against the pinned F2 base without modifying production sources.

Usage (Windows): python scripts/t2082/assess.py [output directory]
The upstream patch is an input preserved in the canonical output directory.
"""
import argparse, datetime, hashlib, json, pathlib, re, subprocess

BASE = '36266fabd4854aa5f97705ae522ee62897ff0fd2'
UPSTREAM = 'c6b24ec1c74647c89b562b78b1aa06f576204dbb'
PREFIX = 'renderer/base133/'

def sha(data): return hashlib.sha256(data).hexdigest()
def git(*args): return subprocess.check_output(['git', *args], stderr=subprocess.DEVNULL)
def main():
    p = argparse.ArgumentParser(); p.add_argument('output', nargs='?', default='V:/masseffect/me1-sw2/out/t2082-f2-sharp-limits'); a = p.parse_args()
    out = pathlib.Path(a.output); out.mkdir(parents=True, exist_ok=True)
    patch = (out/'upstream.patch').read_bytes(); text = patch.decode()
    assert text.startswith('From '+UPSTREAM+' ')
    names = git('ls-tree','-r','--name-only',BASE,'renderer/base133').decode().splitlines()
    contents = {n:git('show',BASE+':'+n) for n in names}
    # All checks use Git blob bytes, independent of CRLF/worktree and concurrent edits.
    sources = {n:b.decode(errors='replace') for n,b in contents.items() if n.endswith(('.h','.cpp'))}
    joined = '\n'.join(sources.values())
    blocks = {
      'sharp_fetch_representation': ('struct SharpFetch', False),
      'sharp_fetch_constructor': ('ConstructSharpFetch', False),
      'runtime_class': ('class Runtime', False),
      'address_space_class': ('class AddressSpace', False),
      'backing_page_table_accessor': ('BackingPages()', False),
      'sync_batch_query': ('IsRegionInSyncBatch', False),
    }
    checks = {}
    for key,(needle,expected) in blocks.items():
        hits = [{'path':n,'line':i+1} for n,s in sources.items() for i,l in enumerate(s.splitlines()) if needle in l]
        assert bool(hits)==expected, (key,hits)
        checks[key] = dict(needle=needle,expected_present=expected,hits=hits,result='PASS_EXPECTED_ABSENCE')
    for rel in ['shader_recompiler/ir/passes/resource_patching_pass.cpp','video_core/renderer_vulkan/vk_runtime.cpp','core/address_space.cpp','core/address_space.h','core/memory.cpp','common/small_vector.h']:
        assert PREFIX+'base/'+rel not in contents, rel
    witnesses = {}
    expected = {
      'base/shader_recompiler/info.h': ['inline T ReadUdSharp(u32 sharp_idx)', 'reinterpret_cast<const T*>(&flattened_ud_buf[sharp_idx])'],
      'base/shader_recompiler/frontend/fetch_shader.cpp': ['std::optional<FetchShaderData> ParseFetchShader', 'T8::Mapped(address, sizeof(u32))', 'end = std::min(end, T8::guest_size)'],
      'base/shader_recompiler/resource.h': ['u32 sharp_idx;', 'ReadUdSharp<AmdGpu::Buffer>'],
      'base/shader_recompiler/specialization.h': ['std::optional<Gcn::FetchShaderData> fetch_shader_data', 'info_.stage == Stage::Vertex'],
      'base/core/memory.h': ['contiguous guest Memory shim active', 'for(auto r:T8::mapped)', 'range overflow'],
      'layers/01/backend.cpp': ['T8::mapped.clear()', 'T8::mapped={{Core::MemoryManager::ManagedMinimum,guest_size}}'],
      'layers/01/vk_rasterizer.cpp': ['pipeline->BindResources(set_writes, buffer_barriers, push_data)'],
    }
    for rel,needles in expected.items():
        n=PREFIX+rel; s=sources[n]; rows=[]
        for needle in needles:
            hits=[i+1 for i,l in enumerate(s.splitlines()) if needle in l]; assert hits,(rel,needle)
            rows.append(dict(needle=needle,lines=hits))
        witnesses[n]=dict(git_blob=git('rev-parse',BASE+':'+n).decode().strip(),sha256=sha(contents[n]),checks=rows)
    sections=[]
    for section in text.split('diff --git ')[1:]:
        first=section.splitlines()[0]; old,new=first.split(); new=new.removeprefix('b/'); old=old.removeprefix('a/')
        relative=new.removeprefix('src/'); path=PREFIX+'base/'+relative
        candidates=[n for n in contents if n==path or n.endswith('/'+pathlib.PurePosixPath(relative).name)]
        hunks=[]
        for part in re.split(r'(?m)^@@ ',section)[1:]:
            header,body=part.split('\n',1)
            # Header context after @@ is not part of the preimage.
            lines=[]
            for l in body.splitlines():
                if l.startswith((' ','-')): lines.append(l[1:])
                elif l.startswith(('+','\\')): continue
                else: break
            if lines:
                before='\n'.join(lines)
                hits=[n for n in candidates if before in sources.get(n,'').replace('\r\n','\n')]
                hunks.append(dict(header='@@ '+header,preimage_sha256=sha(before.encode()),matches=hits))
        sections.append(dict(upstream_old=old,upstream_new=new,local_direct_path=path,local_path_exists=path in contents,candidate_paths=candidates,hunks=hunks))
    plan=pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json')
    data=json.loads(plan.read_text()); renderer=[u for u in data['units'] if u['group']=='renderer']; assert len(renderer)==187
    real=[]
    for u in renderer:
        if any(x in u['unit'] for x in ['fetch_shader','resource_tracking_pass','vk_rasterizer','vk_pipeline_serialization']):
            cmd=u['command']; real.append(dict(unit=u['unit'],source=cmd[cmd.index('-c')+1]))
    assert len(real)==4
    assert not any('vk_runtime.cpp' in u['unit'] or 'resource_patching_pass' in u['unit'] for u in renderer)
    # Reuse T1968's persisted conclusion, never claim recovery of its missing raw artefacts.
    planbytes=git('show',BASE+':docs/PLAN-RENDIMIENTO.md'); plantext=planbytes.decode()
    research=[l for l in plantext.splitlines() if '5112 requiere' in l]
    assert len(research)==1
    result=dict(task='T2082',status='NOT_DIRECTLY_APPLICABLE_MISSING_PREREQUISITES',ready=False,
      base_commit=BASE,upstream_commit=UPSTREAM,upstream_url='https://github.com/shadps4-emu/shadPS4/commit/'+UPSTREAM,
      upstream_patch_sha256=sha(patch),upstream_sections=len(sections),sections=sections,
      missing_prerequisites=checks,local_contract_witnesses=witnesses,
      inherited_compiler_recipe=dict(path='out/t1958-rebuild/replay-plan.json',sha256=sha(plan.read_bytes()),renderer_members=187,selected_sources=real,
        scope='F0 compiler source selection, corroborates absent Runtime/resource-patching translation units; not new compilation or F2 object provenance'),
      research=dict(reference='T1968 persisted conclusion in docs/PLAN-RENDIMIENTO.md',sha256=sha(planbytes),conclusion=research[0],raw_research_recovered=False),
      findings=[
        'SharpFetch and ConstructSharpFetch are prerequisites absent from this tree. Current resources use sharp_idx/TrackSharp; ReadUdSharp already performs one contiguous typed load. Importing the hunk requires resource representation/pass migration outside this commit.',
        'Vulkan Runtime and BarrierTracker files do not exist in this tree or its 187-member compiler plan. Barriers are collected by effective layers/01/vk_rasterizer.cpp and pipeline BindResources. Runtime interval tracking cannot be substituted by copying this patch.',
        'Upstream CopySparseMemory requires AddressSpace::BackingPages with Map/Unmap-maintained 16KiB physical backing entries. This Switch tree has a contiguous arena MemoryManager shim and T8::mapped initialization/reset instead. No AddressSpace implementation exists to receive those hunks.',
        'Fetch parser has local guest-address/range bounds and optional return consumers in specialization, pipeline and serialization. Upstream direct pointer loop cannot replace it without preserving these contracts. Fetch optimization alone would be a partial change, not complete #5112.',
      ],
      decision='Preserve production unchanged; obtain prerequisite port plan before claiming a complete adaptation of #5112. Do not advance #5219.',
      production_files_modified=[],new_switch_objects=[],nro_composed=False,thor_used=False,previous_banks_repeated=False,
      limitations=['This is an incompatibility assessment, not an implemented optimization, equivalence PASS or performance evidence.',
        'Missing prerequisites make a literal/direct transplant inapplicable; they do not prove a future adapted joint port impossible.',
        'T1968 raw research was not located; its committed plan conclusion is reused and checked against pinned sources.'])
    (out/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','ready','base_commit','upstream_sections','new_switch_objects']},indent=2))
if __name__=='__main__': main()
