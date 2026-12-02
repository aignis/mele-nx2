from pathlib import Path
def members(path):
    p = Path(path).read_bytes(); assert p[:8] == b'!<arch>\n'
    pos=8; names=b''; out={}
    while pos < len(p):
        h=p[pos:pos+60]; assert h[58:60] == b'`\n'
        name=h[:16].decode().strip(); size=int(h[48:58]); data=p[pos+60:pos+60+size]
        if name == '//': names=data
        elif name not in ('/', '/SYM64/'):
            if name.startswith('/') and name[1:].isdigit():
                off=int(name[1:]); name=names[off:names.index(b'/\n',off)].decode()
            else: name=name.rstrip('/')
            assert name not in out, name
            out[name]=data
        pos+=60+size+(size&1)
    return out

