"""T882 authorization is only for exact72 (885e9288), never a generic HLE1 bypass."""
from pathlib import Path
import hashlib,json
BASE='885e92889c517e24e5069126df3cbdaa8ea9ae30'
KEYS=['ME1_FAST_HLE','LIFT_NOLOG','LIFT_TRACE_RING','LIFT_T73_SIX_CORE','LIFT_NATIVE_2CORE','LIFT_SYNC_CHECKS','ME1_AUDIO','ME1_HOST_IMPORT_BUFFERS']
def require(receipt):
 if receipt['authorized_base']!=BASE:raise ValueError('HLE authorization is only exact72/885e9288')
 if receipt['policy']!='effective72_FAST_HLE1':raise ValueError('wrong72 HLE policy')
 for row in receipt['objects']:
  p=Path(row['object']);a=Path(row['audit']);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
  if h(p)!=row['sha256'] or h(a)!=row['audit_sha256']:raise ValueError('object/audit fingerprint mismatch')
  m=json.loads(a.read_text())['macros']
  if m.get('ME1_FAST_HLE')!='1' or 'LIFT_NOLOG' not in m or m.get('LIFT_TRACE_RING')!='0':raise ValueError('72 FAST_HLE1/NOLOG/ring0 required')
  if m.get('LIFT_T73_SIX_CORE')!='1' or m.get('LIFT_NATIVE_2CORE')!='1':raise ValueError('72 six-core required')
  fingerprint=hashlib.sha256(json.dumps({k:m.get(k) for k in KEYS},sort_keys=True).encode()).hexdigest()
  if fingerprint!=row['hle_fingerprint']:raise ValueError('HLE72 fingerprint mismatch')
 return len(receipt['objects'])
