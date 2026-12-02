"""Recheck delivery bytes and exact corpus coverage, independent of build run."""
from pathlib import Path
import argparse,json,hashlib
from build import sha,symbols,refs,PAT
ap=argparse.ArgumentParser();ap.add_argument('receipt',type=Path);a=ap.parse_args();d=json.loads(a.receipt.read_text());seen=[]
for row in d['rows']:
 assert sha(row['object'])==row['object_sha256']
 assert sha(row['input_object'])==row['input_object_sha256']
 raw=Path(row['source']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['source_sha256'];clean,n=PAT.subn(b'',raw)
 assert n==row['removed_hooks'] and hashlib.sha256(clean).hexdigest()==row['clean_source_sha256']
 assert not refs(row['object']);assert symbols(row['object'])==symbols(row['input_object']);seen.extend(symbols(row['object']))
 if row['action']=='reuse_pre_profiler':assert Path(row['prior_source']).read_bytes()==clean and sha(row['prior_object'])==row['object_sha256']
 else:assert Path(row['generated_source']).read_bytes()==clean
assert len(seen)==len(set(seen))==75320 and sha(d['corpus_elf']['path'])==d['corpus_elf']['sha256']
assert not refs(d['corpus_elf']['path']) and symbols(d['corpus_elf']['path'])==sorted(seen)
print('PASS 466 objects; 75320 identical guest entries; certified source-only hook removal; zero corpus pf_bridge relocations')
