"""Reverse only a fully hash-bound transport manifest, without overwriting artifacts."""
import argparse,json,pathlib
import transport as t
def reverse(data,m):
 if t.sha(data)!=m['patched_elf_sha256'] or m['base_elf_sha256']!=t.BASE_SHA:raise ValueError('Wrong patched artifact')
 out=bytearray(data)
 for r in m['sites']:
  off=r['file_offset']
  if data[off:off+4].hex()!=r['replacement_instruction_hex']:raise ValueError('Patched word mismatch')
  out[off:off+4]=bytes.fromhex(r['original_instruction_hex'])
 if t.sha(out)!=t.BASE_SHA:raise ValueError('Original identity not restored')
 return bytes(out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--patched',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();b=reverse(a.patched.read_bytes(),json.loads(a.manifest.read_text()))
 with a.out.open('xb') as f:f.write(b)
