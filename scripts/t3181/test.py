"""Preflight must report missing producer evidence and reject wrong NRO SHA."""
from pathlib import Path
import run as m
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3181';nro=R/'out/t2643/F4-V1-T2592-ME1.nro'
r=m.run(nro,'ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632',O/'preflight-test');assert not r['eligible'] and len(r['missing'])==10
r=m.run(nro,'0'*64,O/'wrong-sha');assert not r['eligible'] and 'NRO SHA mismatch' in r['missing']
print('PASS missing evidence explicit; wrong NRO rejected; no session claimed')


