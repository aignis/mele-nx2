from pathlib import Path
import json,hashlib,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=read(O/'verification.json');s=read(O/'startup-dossier.json');old=(R/v['parent']['elf_final']['path']).read_bytes();new=(R/v['artifacts']['elf_final']['path']).read_bytes();deltas=[]
for row in s['tls']:
 a,b=row['parent_header'],row['candidate_header'];assert (a[1],a[2],a[5],a[8])==(b[1],b[2],b[5],b[8])
 if a[1]!=8:
  x=old[a[4]:a[4]+a[5]];y=new[b[4]:b[4]+b[5]];indices=[i for i,(l,r) in enumerate(zip(x,y)) if l!=r];deltas.append(dict(section=row['section'],different_byte_offsets=indices,interpretation='Independent pointer semantic review required when payload differs'))
s['TLS_check']='PASS layout/sizes/flags/alignment I02; initialized payload semantics reserved for independent review';s['TLS_payload_deltas']=deltas
v['checks']['TLS_layout_sizes_flags_alignment']='PASS_EXACT_I02';v['checks']['TLS_payload']='PENDING_INDEPENDENT_REVIEW' if any(r['different_byte_offsets'] for r in deltas) else 'PASS_EXACT_I02'
v['activation']=read(R/'out/night-20261201/fast-strlen/activation.json');v['activation_sha256']=sha(R/'out/night-20261201/fast-strlen/activation.json');v['checks']['DMB_diagnostic_sampling_preserved']='Sole lift_dispatch.o substitution; unchanged bare_dispatch_guest and corpus hashes; producer banks reused.'
v['limitations']=v['input_recipe']['limitations'];(O/'startup-dossier.json').write_text(json.dumps(s,indent=2));v['startup_dossier_sha256']=sha(O/'startup-dossier.json');(O/'verification.json').write_text(json.dumps(v,indent=2))
(O/'closure-t1837.json').write_text(json.dumps(dict(task='T1837',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),verification_sha256=sha(O/'verification.json'),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},pending=['Independent review and final ISA; no FTP']),indent=2));print('READY_FOR_REVIEW_ISA',v['artifacts']['nro'],'TLS',deltas)
