"""Negative gates: partial corpus, hidden old inputs, duplicate output, reused root."""
import copy
from pathlib import Path
import tempfile
import unittest
from pipeline import validate

class Gates(unittest.TestCase):
    def test_fail_closed(self):
        base={'identity_sha256':'a'*64,'input_manifest_sha256':'b'*64,'selected':[{'path':'/old/code_000.o','kind':'corpus'},{'path':'/old/bridge.o','kind':'bridge'}]}
        p={'base_identity_sha256':'a'*64,'input_manifest_sha256':'b'*64,'generator_commit':'c'*40,'generator_sha256':'d'*64,'generation_command':['emit'],'object_root':'/tmp/me1-build/t2874-uncreated-test','forbidden_symbols':['old_bridge'],'required_guest_symbols':['guest_0'],'jobs':[]}
        for i,row in enumerate(base['selected']):
            obj=p['object_root']+f'/{i}.o';src=f'/new/{i}.cpp'
            p['jobs'].append(dict(replaces=row['path'],object=obj,source=src,command=['g++','-c',src,'-MMD','-o',obj],transform_spec='spec',depfile='dep',receipt='receipt'))
        self.assertEqual(validate(base,p)['replacements'],2)
        variants=[]
        q=copy.deepcopy(p);q['jobs'].pop();variants.append(q)
        q=copy.deepcopy(p);q['jobs'][0]['command'].insert(1,'/old/code_000.o');variants.append(q)
        q=copy.deepcopy(p);q['jobs'][1]['object']=q['jobs'][0]['object'];variants.append(q)
        q=copy.deepcopy(p);q['forbidden_symbols']=[];variants.append(q)
        for q in variants:
            with self.assertRaises(AssertionError): validate(base,q)

if __name__=='__main__': unittest.main()
