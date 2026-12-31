import importlib.util, json, pathlib, unittest, tempfile
p=pathlib.Path(__file__).resolve().parents[1]/'dot-video-editor/scripts/editor.py'
spec=importlib.util.spec_from_file_location('editor',p); e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
class EngineTests(unittest.TestCase):
 def test_pause_cut(self): self.assertEqual(e.keeps_from_silence(10,[(2,4),(7,9)],.15,[]),[[0,2.15],[3.85,7.15],[8.85,10]])
 def test_boundary_silence(self): self.assertEqual(e.keeps_from_silence(10,[(0,2),(8,10)],.2,[]),[[1.8,8.2]])
 def test_protect_words(self): self.assertEqual(e.keeps_from_silence(6,[(1,5)],.1,[{'start':2,'end':3,'text':'fala'}]),[[0,1.1],[1.9,3.1],[4.9,6]])
 def test_all_silence(self): self.assertEqual(e.keeps_from_silence(6,[(0,6)],.1,[]),[[0,6]])
 def test_retime(self): self.assertEqual(e.retime_words([{'start':0.5,'end':1,'text':'Oi'},{'start':4.2,'end':4.7,'text':'Geian'},{'start':2.5,'end':3,'text':'cortado'}],[[0,2],[4,6]]),[{'start':.5,'end':1.0,'text':'Oi'},{'start':2.2,'end':2.7,'text':'Geian'}])
 def test_validate(self):
  for r in ([[0,3],[2,4]],[[0,7]],[[1,1]],[[0,float('nan')]],[]):
   with self.assertRaises(ValueError): e.validate_keeps(r,6)
 def test_ass_injection(self): self.assertNotIn('\\pos',e.ass_escape('{\\pos(10,20)}FAKE'))
 def test_dimensions(self): self.assertEqual(e.output_size('vertical',1080,1920,1080),(1080,1920)); self.assertEqual(e.output_size('horizontal',1080,1920,1080),(1920,1080)); self.assertEqual(e.output_size('original',1920,1080,720),(1280,720))
if __name__=='__main__': unittest.main()
