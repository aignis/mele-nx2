"""Validate the existing HLE pad script and report only observed guest reads."""
import math,re

def validate_pad_script(spec):
    if not spec:return
    for item in spec.split('+'):
        match=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)-([0-9]+(?:\.[0-9]+)?):(0x[0-9a-fA-F]+|[0-9]+)',item)
        if not match:raise ValueError('Invalid pad interval: '+item)
        a,b=float(match[1]),float(match[2]);mask=int(match[3],0)
        if not (math.isfinite(a) and math.isfinite(b) and 0<=a<b and 0<=mask<=0xffffffff):
            raise ValueError('Invalid pad bounds: '+item)

def pad_evidence(log,spec):
    events=[dict(seconds=float(t),mask=int(m,16),reads=int(n)) for t,m,n in re.findall(r'PAD_SCRIPT t=([0-9.]+) mask=0x([0-9a-fA-F]+) reads=(\d+)',log)]
    return dict(script=spec,first_guest_read='PAD_SCRIPT first_read' in log,events=events,
                nonzero_guest_events=sum(e['mask']!=0 for e in events))
