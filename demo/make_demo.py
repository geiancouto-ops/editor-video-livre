"""Gera material de teste sintético e original, sem mídia de terceiros.
Dependência de demonstração: pip install espeakng-loader
"""
import ctypes as C, sys, pathlib, wave, subprocess, json
import espeakng_loader as es
ROOT=pathlib.Path(__file__).resolve().parent
lib=C.CDLL(es.get_library_path())
lib.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int]
lib.espeak_Initialize.restype=C.c_int
rate=lib.espeak_Initialize(2,0,str(pathlib.Path(es.get_data_path()).parent).encode(),0)
if rate<=0: raise RuntimeError('espeak init')
assert lib.espeak_SetVoiceByName(b'pt-br')==0
lib.espeak_SetParameter(1,155,0)
CALLBACK=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.c_void_p)
chunks=[]
@CALLBACK
def callback(wav,n,events):
    if wav and n>0: chunks.append(C.string_at(wav,n*2))
    return 0
lib.espeak_SetSynthCallback.argtypes=[CALLBACK];lib.espeak_SetSynthCallback(callback)
lib.espeak_Synth.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.POINTER(C.c_uint),C.c_void_p]
phrases=["Olá, hoje vamos testar o nosso editor de vídeo.","Ele corta as pausas e cria legendas automaticamente.","Projeto aberto, gratuito e construído em conjunto."]
secs=[]; files=[]
for i,p in enumerate(phrases):
    chunks.clear(); b=p.encode('utf-8')+b'\0'
    if lib.espeak_Synth(b,len(b),0,1,0,1,None,None)!=0: raise RuntimeError('espeak synth')
    lib.espeak_Synchronize(); data=b''.join(chunks)
    name=ROOT/f'fala_{i+1}.wav'
    with wave.open(str(name),'wb') as w: w.setparams((1,2,rate,0,'NONE','not compressed'));w.writeframes(data)
    secs.append(len(data)/2/rate);files.append(str(name))
lib.espeak_Terminate()
# Falas separadas por pausas de 2,2s e 2,6s; esta fixture permite medir cortes.
audio=ROOT/'demo_audio.wav'; gap=[2.2,2.6]; filters=[]
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y']
for file in files: cmd += ['-i',file]
for i in range(3):
    filters.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=mono[a{i}]')
for i,s in enumerate(gap): filters.append(f'anullsrc=r=48000:cl=mono,atrim=duration={s}[s{i}]')
filters.append('[a0][s0][a1][s1][a2]concat=n=5:v=0:a=1[a]')
subprocess.run(cmd+['-filter_complex',';'.join(filters),'-map','[a]',audio],check=True)
# Imagens de teste originais com barras e grade temporal, sem material protegido.
duration=sum(secs)+sum(gap)
source=ROOT/'demo_original.mp4'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i',f'color=c=0x102a33:s=540x960:r=30:d={duration:.4f}','-i',audio,'-vf',"drawbox=x=30:y=30:w=480:h=900:color=0x4d7b80:t=2,drawbox=x=30:y=30:w=9:h=900:color=0xe7b94d:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='EDITOR VÍDEO LIVRE':fontcolor=white:fontsize=33:x=(w-tw)/2:y=195,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='EXPERIMENTO 001':fontcolor=0xe7b94d:fontsize=17:x=(w-tw)/2:y=158,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Cortes e legendas locais':fontcolor=white:fontsize=22:x=(w-tw)/2:y=255,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Fala sintética de teste':fontcolor=0x96b7ba:fontsize=15:x=(w-tw)/2:y=865",'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-shortest',source],check=True)
print(json.dumps(dict(source=str(source),phrases=phrases,spoken=secs,pauses=gap,duration=duration),ensure_ascii=False))
