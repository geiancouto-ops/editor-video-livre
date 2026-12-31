"""Integração real por CLI; sem modelo nem acesso à rede."""
import hashlib, json, pathlib, shutil, subprocess, sys, tempfile, unittest
EDITOR=pathlib.Path(__file__).resolve().parents[1]/'dot-video-editor/scripts/editor.py'
@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg necessário')
class Integration(unittest.TestCase):
 def cmd(self,*args,ok=True):
  p=subprocess.run([sys.executable,str(EDITOR),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(p.returncode==0,ok,p.stderr);return p
 def test_process(self):
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d); src=d/'fonte original ç.mp4'; proj=d/'projeto.json'; out=d/'vídeo final.mp4'
   subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=blue:s=320x180:r=30:d=6','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=6','-af',"volume=enable='between(t,2,4)':volume=0",' -shortest'.strip(),'-c:v','libx264','-c:a','aac',str(src)],check=True)
   before=hashlib.sha256(src.read_bytes()).hexdigest()
   self.cmd('analyze',src,'--project',proj,'--no-transcribe')
   p=json.loads(proj.read_text()); self.assertGreater(len(p['keeps']),1)
   p['words']=[{'start':.25,'end':.65,'text':'Olá'},{'start':4.6,'end':5.1,'text':'mundo'}]
   proj.write_text(json.dumps(p,ensure_ascii=False),encoding='utf-8')
   self.cmd('render',proj,'--output',out,'--format','vertical','--quality','720','--srt')
   self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),before)
   meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out)]))
   video=meta['streams'][0]; self.assertEqual((video['width'],video['height']),(720,1280))
   self.assertLess(float(meta['format']['duration']),5)
   self.assertIn('mundo',out.with_suffix('.srt').read_text())
   output_hash=hashlib.sha256(out.read_bytes()).hexdigest()
   self.cmd('render',proj,'--output',out,ok=False)
   self.cmd('render',proj,'--output',src,'--overwrite',ok=False)
   self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(),output_hash)
   self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),before)
 def test_silent_source(self):
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d);src=d/'silent.mp4';proj=d/'p.json';out=d/'out.mp4'
   subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=gray:s=320x180:r=30:d=1','-c:v','libx264',str(src)],check=True)
   self.cmd('analyze',src,'--project',proj)
   p=json.loads(proj.read_text());self.assertFalse(p['media']['audio'])
   self.cmd('render',proj,'--output',out)
   self.assertTrue(out.exists())
if __name__=='__main__': unittest.main()
