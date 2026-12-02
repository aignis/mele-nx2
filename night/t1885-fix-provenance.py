from pathlib import Path
p=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-object/generate.py');s=p.read_text();s=s.replace("repo=str(ROOT);git=", "on_object=TMP/('code_125-on-'+args.source_commit[:12]+'.o')\n repo=str(ROOT);git=");s=s.replace("TMP/'code_125-on.o'",'on_object');s=s.replace("output=cmd(command) if not (on_object).exists() else b'REUSED existing object; validation-only retry\\n';", "assert not on_object.exists(),'Never replace an existing object';output=cmd(command);")
p.write_text(s)
