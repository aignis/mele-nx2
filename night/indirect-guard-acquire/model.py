"""Bounded message-passing contract model, not an AArch64 formal model."""
import json
from pathlib import Path
# Writer D=1; release G=0. Reader reads that particular G write, then D.
# Only release/acquire read-from adds hb(Dwrite,Dread). Enumerate D observations.
def observations(release,acquire,reads_new,write_before=True):
 return [1] if release and acquire and reads_new and write_before else [0,1]
checks={
 'release0_acquire0_reads_new_no_stale':observations(True,True,True)==[1],
 'mutant_relaxed_guard_stale_allowed':0 in observations(True,False,True),
 'mutant_relaxed_writer_stale_allowed':0 in observations(False,True,True),
 'mutant_old_zero_not_synchronized':0 in observations(True,True,False),
 'mutant_payload_after_release_not_published':0 in observations(True,True,True,False),
 'mutant_slow_relaxed_payload_not_published':0 in observations(True,False,True),
 'immutable_zero_no_payload_equivalence':observations(False,True,False)==observations(False,False,False),
 'acquire_does_not_force_read_new':0 in observations(True,True,False)}
assert all(checks.values())
Path(__file__).with_name('model-results.json').write_text(json.dumps(dict(status='PASS_BOUNDED_ABSTRACT_CONTRACT_MODEL',checks=checks,limits=['No AArch64 axiomatic or hardware execution','No liveness/fairness bound','Reads-from choice explicit; equal numeric zero does not identify publication epoch','Immutable-zero case concerns only absent payload publication, not alias absence or downstream program equivalence']),indent=2))
print('MODEL',len(checks),'checks PASS')
