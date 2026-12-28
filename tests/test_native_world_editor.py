import hashlib
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'tools'))
from native_world_editor import source_for,read_cell,build
from native_scene import parse_records,edit_translation


class NativeWorldEditorTests(unittest.TestCase):
    def test_cell_path_injection_rejected(self):
        with self.assertRaises(ValueError): source_for('../../A32')
    def test_unknown_cell_rejected(self):
        with self.assertRaises(ValueError): source_for('A999999')
    def test_a32_unique_archive_owner(self):
        archive,entry=source_for('A32'); self.assertEqual(archive.name,'infamous2.psarc_s'); self.assertEqual(entry,'/A32.xpp')
    def test_exact_reference_and_building_record(self):
        _,_,raw,names=read_cell('A32'); _,records=parse_records(raw,names,'a32')
        self.assertEqual(len(records),881); self.assertEqual(names[records[870].resource_oid],'WF_BFP_G_1001')
        self.assertEqual(records[870].translation[2],0)
    def test_one_building_edit_preserves_all_other_records(self):
        _,_,raw,names=read_cell('A32'); original_hash=hashlib.sha256(raw).hexdigest(); _,before=parse_records(raw,names,'a32')
        result,audit=edit_translation(raw,names,'a32',870,(0,0,2000)); _,after=parse_records(result,names,'a32')
        self.assertEqual(before[:870],after[:870]); self.assertEqual(before[871:],after[871:]); self.assertEqual(before[870].basis,after[870].basis)
        self.assertEqual(after[870].translation[2],2000); self.assertFalse(audit['physics_modified']); self.assertEqual(hashlib.sha256(raw).hexdigest(),original_hash)
    def test_existing_experiment_refused_before_any_write(self):
        with self.assertRaises(ValueError): build('A32',870,(0,0,2000),0,1,'neon-a32-building-lift-01')

if __name__=='__main__': unittest.main()
