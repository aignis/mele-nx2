"""Wire-independent invariants for a generation-tagged, loss-free published prefix.
T3150 adapter must supply recorded generation/ID values, never inferred values.
"""
def require(ok, message):
    if not ok:
        raise ValueError(message)


def interval(a, b, frames, retained):
    # Normalized boundaries: generation, present ID, loss count, validity.
    for p in (a, b):
        require(p['valid'] is True, 'invalid published boundary')
        require(type(p['generation']) is int and p['generation'] > 0, 'invalid generation')
        require(type(p['present']) is int and p['present'] >= 0, 'invalid published ID')
        require(type(p['loss']) is int and p['loss'] == 0, 'published loss')
    require(a['generation'] == b['generation'], 'generation changed across interval')
    require(type(frames) is int and frames > 0, 'invalid SAMPLER frame delta')
    require(b['present'] - a['present'] == frames, 'present/SAMPLER frame mismatch')
    ids = list(range(a['present']+1, b['present']+1))
    require(all((a['generation'], i) in retained for i in ids), 'missing retained published ID')
    return ids
