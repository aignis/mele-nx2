"""Minimal loader header for host tests; never an executable Switch artifact."""

def nro_header(build_id):
    data = bytearray(0x60)
    data[0x10:0x14] = b'NRO0'
    data[0x40:0x50] = bytes.fromhex(build_id)
    assert len(data) == 0x60
    return bytes(data)


def loader_source(out, build_id):
    path = out / 'fixture_nro_header.c'
    values = ','.join(str(b) for b in nro_header(build_id))
    path.write_text('const unsigned char fixture_nro_start[0x60] = {' + values + '};\n')
    return path
