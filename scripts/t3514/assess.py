"""Assess one retained upstream fragment against immutable F4; never compile a candidate."""
from pathlib import Path
import subprocess,json,hashlib,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3514';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];base='1322890a6d28708e1c55879b2825b3227c39711c'
sha=lambda b:hashlib.sha256(b).hexdigest()
files={}
for p,needles in {
 'renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h':['using ImageBindingInfo = std::pair','static_vector<ImageBindingInfo'],
 'renderer/base133/layers/01/vk_rasterizer.cpp':['BindTextures(*stage, binding);','image_bindings.clear();','image_bindings.emplace_back','for (auto& [image_id, desc] : image_bindings)'],
 'renderer/base133/base/video_core/texture_cache/texture_cache.h':['struct ImageDesc','ImageDesc() = default','BindingType type{BindingType::Texture}'],
}.items():
 b=subprocess.check_output(G+['show',base+':'+p]);s=b.decode();hits={n:[i+1 for i,l in enumerate(s.splitlines()) if n in l] for n in needles};assert all(hits.values()),(p,hits);files[p]=dict(sha256=sha(b),anchors=hits)
p=R/'out/t2531/upstream.patch';patch=p.read_bytes();assert patch.startswith(b'From 8e23388af83fe31ec6372a29e3940e2b459dfc6d ')
assert b'+    std::array<ImageBinding, Shader::NUM_IMAGES> image_bindings;' in patch
upstream=dict(commit='8e23388af83fe31ec6372a29e3940e2b459dfc6d',pr=5219,patch=str(p),sha256=sha(patch))
profile=Path('metadata/tasks/T2772/residual.json');pb=profile.read_bytes();d=json.loads(pb);assert 'renderer not linked' in d['identity']['scope']
evidence=[]
for rel in ['out/t2842/receipt.json','out/t2844/verification.json','out/t2531/bindings.patch']:
 p=R/rel;evidence.append(dict(path=str(p),sha256=sha(p.read_bytes())))
prior=json.loads((R/'out/t2842/receipt.json').read_text())
for name,row in prior['tests'].items():
 p=R/'out/t2842'/name
 if p.exists():assert sha(p.read_bytes())==row['sha256']
r=dict(task='T3514',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='CONCRETE_UPSTREAM_FRAGMENT_IDENTIFIED_PERFORMANCE_ESTIMATE_BLOCKED_NO_COMPILE',base=base,upstream=upstream,local_delta_commit='c71ae499c713842fa34e75b88c0c6474e85fa229',local_test_commit='aa42b15a',files=files,evidence=evidence,
 profile=dict(path=str(profile),sha256=sha(pb),identity=d['identity'],reason_not_cp='9213 samples from main TID 7659 on Thor; renderer not linked. No CP attribution, no BindTextures sample share, no per-publication denominator.'),
 selected_change='Only #5219 fixed ImageBinding array, adapted by T2531/T2842; no BucketEntry, LRU, locking, formats or scanner changes. Full #5219 remains incomplete.',
 active_route='F4 Rasterizer binding loop invokes BindTextures for shader stages; BindTextures clears/emplace_backs image_bindings then runs a second rebind pass. This proves an unconditional code route, not physical invocation counts.',
 removed_work=['static_vector size updates and emplace bookkeeping','default ImageDesc construction for null/invalid descriptors; replace with explicit image_id/type reset'],
 preserved_work=['No heap allocation removal: baseline is static_vector, not vector','Non-null ImageDesc reconstruction, descriptor reads, FindImage/RefreshImage, second rebind pass, resource/barrier/lifetime work remain','No attributed hot CP function is replaced in full'],
 estimate=dict(expected_switch_ms_per_publication=None,reason='No CP profile or representative BindTextures invocation/null-descriptor counts or hardware per-operation costs available in cited inputs. Cannot responsibly provide positive numeric expected gain.',theoretical_ceiling='At most the removed container/default-initialization portion of BindTextures CPU per publication. That portion is unmeasured; even the whole BindTextures CPU is unknown. Historical total CP 75.442 ms/frame is neither this ceiling nor a publication-normalized estimate.',decision='PARK before candidate build; do not replace missing attribution with main-thread profile or assume zero cost means measured zero gain.'),
 risks=['Rasterizer layout changes: coherent rebuild of backend, Liverpool, rasterizer, shader_hle; T2844 objects predate current autonomous/capture contracts and cannot simply replace final control consumers','Null binding after storage must reset BindingType::Texture to prevent stale storage semantics','Capacity guards, variable descriptor arrays and storage mip fallback must preserve valid range; no claim that bounds policy improves performance','Placement reconstruction and destruction must be valid for actual ImageDesc member lifetimes, not only fixture types','Mid-frame resource updates still require the second binding pass; never remove it'],
 directed_tests=['Reuse verified T2842 1000 reuse cycles/null-after-storage/variable-count/capacity64 fixture and QEMU evidence as prior snippet-only tests','If reopened, exercise actual ImageDesc and production BindTextures, null/invalid/storage transitions, mip-fallback arrays, counts 0/1/64 and capacity rejection; compare ordered descriptors and image updates','Verify coherent all-four header consumers against exact F4-plus-single-delta sources and object receipts'],
 delivery_gates_872=['Independent review and linked ISA; check_nro and all final exports/layout consumers','Directed tests plus native Vulkan control/candidate pair exercising this actual binding path, identical image/readback; generic Blackbox image is insufficient','R0 blocked exception does not mean PASS graphical QEMU, nor full #5219 equivalence','Only after engineering gates and justified estimate: F4/candidate diagnostic OFF, 100s autonomous, visible progress and automatic exit; compare ms/publication beyond variance'],
 next_input='Existing CP self-PC/callchain data with BindTextures cost and comparable publication count; otherwise explicitly authorize an exploratory measurement with unknown gain. No new diagnostic requested by this assessment.',compiled=False,production_modified=False)
(O/'assessment.json').write_text(json.dumps(r,indent=2));print(r['status']);print(json.dumps(files,indent=2))
