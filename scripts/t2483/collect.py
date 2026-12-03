"""Read-only incident evidence collection; no console connection or renderer writes."""
import collections, hashlib, json, pathlib, sqlite3, zipfile
ROOT = pathlib.Path('V:/masseffect/me1-sw2')
DATA = pathlib.Path('C:/Users/halco/AppData/Local/RelevoHost/data')
OUT = ROOT / 'out/t2483'
OUT.mkdir(parents=True, exist_ok=True)
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
photo = DATA/'uploads/617005C5-16A7-4157-A62C-274C29D9E603/1796298169356-iphone-1796298170.jpg'
messages=[]
for p in (DATA/'threads').glob('*.json'):
    for i in read(p).get('items', []):
        s=i.get('text','')
        if i.get('kind')=='user' and 'from' not in i and any(x in s.lower() for x in ['lila','loader2','purple','morado']):
            messages.append(dict(thread=p.name,id=i.get('id'),date=i.get('date'),text=s))
c=sqlite3.connect('file:'+str(DATA/'teams/ledger.db')+'?mode=ro',uri=True)
logs=[dict(zip(['id','by','ref','text'],r)) for r in c.execute("select id,by,ref,text from log where id in (select rowid from log_fts where log_fts match 'lila OR purple OR magenta OR loader2') order by id")]
archive=OUT/'incident.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(photo,photo.name)
    z.writestr('relevo-evidence.json',json.dumps(dict(messages=messages,logs=logs),ensure_ascii=False,indent=2))
a=read(ROOT/'out/t2330-af/link-index.json')['inputs']
b=read(ROOT/'out/t2438-f4-switch/identity.json')['selected']['switch']
def key(s):
    n=pathlib.PurePosixPath(s).name
    return 'dispatch_gen.o' if n=='switch-dispatch_gen.o' else n
aa={key(k):(k,v) for k,v in a.items()};bb={key(k):(k,v) for k,v in b.items()}
assert len(aa)==len(a)==len(bb)==len(b)==537
assert aa.keys()==bb.keys()
rows=[]
for n in sorted(aa):
    x,h=aa[n];y,j=bb[n]
    rows.append(dict(member=n,reference=x,candidate=y,reference_sha256=h,candidate_sha256=j,changed=h!=j))
renderer=next(r for r in rows if r['member']=='libvideocore-f2.a')
assert not renderer['changed']
# Rehash the shared renderer and final NROs, rather than infer identity from source history.
physical={}
for p in [renderer['candidate'],'/mnt/v/masseffect/me1-sw2/out/t2330-af/F3-AF-ME1.nro','/mnt/v/masseffect/me1-sw2/out/t2438-f4-switch/F4-ME1.nro']:
    physical[p]=sha(p.replace('/mnt/v/','V:/'))
assert physical[renderer['candidate']]==renderer['candidate_sha256']
changed=[r['member'] for r in rows if r['changed']]
result=dict(task='T2483',status='CAUSE_UNRESOLVED_PRECISE_MISSING_EVIDENCE',
 photo=dict(source=str(photo),sha256=sha(photo),archive=str(archive),archive_sha256=sha(archive)),
 observation='Photo shows localized violet/blue rectangular artifacts over a recognizable scene; HUD remains legible. User says loader2 episode was similar to last photo, not that this photo identifies its frame.',
 antecedents='Relevo ledger FTS and available session user messages: loader2 crash in NRO85; no established same violet defect or comparable F3-AF control in retrieved evidence.',
 physical_hashes=physical,inputs=rows,changed_count=len(changed),changed_non_corpus=[n for n in changed if not n.startswith('code_')],unchanged_count=537-len(changed),
 delta_scope='Input manifests: corpus and dispatch changed; renderer archive and runtime shared. Input hashes do not imply identical linked addresses, timing, guest PM4 contents, resources or toolchain libraries.',
 diagnostics=dict(source='renderer/switch_videocore/abi/backend.cpp:306-319,434-443; runtime/switch/source/lift_session.c:200-220',limits='Native readback is excluded on Switch. Present counters/dirty scanner telemetry cannot identify bad texture or establish publication ordering from a photo. ISA/QEMU/CPU Thor gates do not establish graphical equivalence.'),
 missing=['Verified F4 build/run identity and complete already-recorded logs around loader2 (t8-upstream, session, sampler, incidents/terminal if present); T2480 discarded without downloaded artifacts at inspection.', 'Frame/time association between photo and run; photo HUD gives no reliable run identity or resource address.', 'Existing F3-AF image/log at same loader2 scene and conditions to distinguish preexisting defect from F4 regression; not present in retrieved evidence.', 'If existing logs lack per-resource/PM4 data, they cannot discriminate stale publication from image format/tiling/cache/shader defects. No root cause attribution without that evidence.'],
 hypotheses_unproven=['Changed guest ordering may expose stale graphics input/publication.', 'Shared renderer/resource handling defect may predate F4.'],
 actions_not_taken=['No renderer changes','No speculative fix','No physical test','No FTP','No rebuild'],
 source_receipts=['metadata/tasks/T2440/receipt.json','metadata/tasks/T2446/review.json','metadata/tasks/T2452/result.json'])
for p in [OUT/'diagnosis.json',pathlib.Path('metadata/tasks/T2483/diagnosis.json')]:
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(changed=len(changed),unchanged=537-len(changed),changed_non_corpus=result['changed_non_corpus'],unchanged_corpus=[r['member'] for r in rows if not r['changed'] and r['member'].startswith('code_')],renderer_sha256=renderer['candidate_sha256'],archive_sha256=sha(archive))))
