"""Reuse T2040's dependency discovery and committed-source freezing for T2149."""
import pathlib

p = pathlib.Path('scripts/t2040/prepare.py')
s = p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page', 't2149-5219-walk').replace('t2040', 't2149').replace('T2040', 'T2149')
s = s.replace("'scripts/t2149'", "'scripts/t2149','scripts/t2040'")
s = s.replace("shadPS4#5240/145932bf5", "shadPS4#5219/8e23388af stateless traversal only")
exec(compile(s, str(p), 'exec'))
