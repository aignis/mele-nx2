import importlib.util
from pathlib import Path
import subprocess,tempfile,unittest
spec=importlib.util.spec_from_file_location('t8_link_inventory',Path(__file__).resolve().parents[1]/'scripts/t8_link_inventory.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class LinkInventoryTests(unittest.TestCase):
    def test_dependency_aliases_are_canonicalized(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'include').mkdir();header=root/'include/layout.h';header.write_text('// layout\n')
            result=m.normalized_dependencies('target.o: alias/../include/layout.h\\\n other.h\n',root)
            self.assertIn(str(header.resolve()),result)
    def test_json_keeps_long_names_and_allocation_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);name='.layout_'+('long_template_'*25)
            (root/'sections.s').write_text('.section '+name+',"aw"\n.long 1\n.section .not_alloc,""\n.byte 0\n')
            subprocess.run(['cc','-c',str(root/'sections.s'),'-o',str(root/'sections.o')],check=True)
            rows={row['Name']['Name']:row for row in m.elf_sections(root/'sections.o')}
            self.assertIn(name,rows)
            self.assertTrue(rows[name]['Flags']['Value'] & 2)
            self.assertFalse(rows['.not_alloc']['Flags']['Value'] & 2)
    def test_unknown_real_object_rejected_before_link(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'source.c').write_text('int inventory_probe(void){return 1;}\n')
            subprocess.run(['cc','-c',str(root/'source.c'),'-o',str(root/'unknown.o')],check=True)
            with self.assertRaisesRegex(m.ProvenanceError,'unknown/ambiguous direct object'):
                m.direct_entry('unknown.o',root,{})
            self.assertFalse((root/'final.elf').exists())
    def test_duplicate_named_real_members_need_unique_provenance(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'source.c').write_text('int inventory_probe(void){return 1;}\n')
            objects=[]
            for directory in ['first','second']:
                path=root/directory;path.mkdir();obj=path/'same.o'
                subprocess.run(['cc','-c',str(root/'source.c'),'-o',str(obj)],check=True);objects.append(obj)
            self.assertEqual(objects[0].read_bytes(),objects[1].read_bytes())
            archive=root/'ambiguous.a';subprocess.run(['ar','qc',str(archive),*map(str,objects)],check=True)
            self.assertEqual(subprocess.check_output(['ar','t',str(archive)],text=True).splitlines(),['same.o','same.o'])
            candidates=[dict(absolute_output=str(obj),file=str(root/'source.c')) for obj in objects]
            with self.assertRaisesRegex(m.ProvenanceError,'unknown/ambiguous archive member'):
                m.member_entry('same.o',objects[0].read_bytes(),candidates)
            inventory=m.Inventory.__new__(m.Inventory)
            inventory.archives={'negative':dict(packed=str(archive),rows=[dict(member='same.o',force_rebuild=True)])}
            with self.assertRaisesRegex(m.ProvenanceError,'ambiguous original member was not rebuilt'):
                inventory.finalize_archives()
            self.assertFalse((root/'final.elf').exists())
            self.assertEqual(m.member_entry('same.o',objects[0].read_bytes(),candidates[:1]),candidates[0])
if __name__=='__main__':unittest.main()
