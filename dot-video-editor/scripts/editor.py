#!/usr/bin/env python3
"""Cortes não destrutivos, transcrição local e renderização de vídeos."""
from __future__ import annotations
import argparse, hashlib, json, math, os, pathlib, re, shutil, subprocess, sys, tempfile
from typing import Iterable

VERSION = "0.1.0"
Path = pathlib.Path
PRESETS = {
 "clean": ("Arial","&H00FFFFFF","&H00000000","&H00000000","&H0000D9FF"),
 "editorial": ("Georgia","&H00FFFFFF","&H00181714","&H00181714","&H0070D7F8"),
 "impact": ("Arial","&H00FFFFFF","&H00141414","&H00141414","&H0041E8F8"),
}
def run(args, *, cwd=None):
    p=subprocess.run([str(a) for a in args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf-8',errors='replace',check=False)
    if p.returncode != 0:
        raise RuntimeError(f"{Path(args[0]).name}: {p.stderr[-3000:].strip()}")
    return p
def tool(name):
    p=shutil.which(name)
    if not p: raise RuntimeError(f"Instale {name} e adicione ao PATH.")
    return p
def probe(path):
    j=json.loads(run([tool('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',path]).stdout)
    v=next((s for s in j['streams'] if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')),None)
    if not v: raise ValueError("O arquivo precisa conter vídeo.")
    duration=float(j['format']['duration']); w,h=int(v['width']),int(v['height'])
    rotation=next((x.get('rotation',0) for x in v.get('side_data_list',[]) if 'rotation' in x),0)
    if abs(rotation)%180==90: w,h=h,w
    if not math.isfinite(duration) or duration<=0: raise ValueError("Duração inválida.")
    aud=next((s for s in j['streams'] if s.get('codec_type')=='audio'),None)
    return dict(duration=round(duration,6),width=w,height=h,audio=bool(aud),video_index=v['index'],audio_index=aud['index'] if aud else None)
def sha(path):
    digest=hashlib.sha256()
    with open(path,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): digest.update(block)
    return digest.hexdigest()
def atomic_write(path,text,overwrite=False):
    path=Path(path)
    if path.exists() and not overwrite: raise ValueError(f"Arquivo já existe: {path}")
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False,newline='\n') as f:
        f.write(text); tmp=f.name
    try: os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def finite(v):
    return isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v)
def validate_keeps(keeps,duration):
    if not isinstance(keeps,list) or not keeps or len(keeps)>300: raise ValueError("Marque de 1 a 300 trechos para manter.")
    prev=0
    for k in keeps:
        if not isinstance(k,list) or len(k)!=2 or not all(finite(x) for x in k): raise ValueError("Trecho inválido.")
        a,b=k
        if a<prev-1e-6 or b<=a or a<0 or b>duration+1e-6: raise ValueError("Trechos sobrepostos, fora da duração ou vazios.")
        if b-a<.04: raise ValueError("Trecho inferior a 40 ms.")
        prev=b
    return keeps
def merge(intervals, gap=0):
    out=[]
    for a,b in sorted(intervals):
        if b<=a: continue
        if out and a<=out[-1][1]+gap: out[-1][1]=max(b,out[-1][1])
        else: out.append([a,b])
    return out
def keeps_from_silence(duration,silences,pad=.15,words=()):
    if not finite(duration) or duration<=0 or not finite(pad) or pad<0: raise ValueError("Duração/margem inválida.")
    # Protege fala reconhecida mesmo que o detector de volume a confunda com silêncio.
    protect=merge([(max(0,w['start']-pad),min(duration,w['end']+pad)) for w in words if w['end']>w['start']])
    cuts=[]
    for a,b in merge([(max(0,a),min(duration,b)) for a,b in silences if finite(a) and finite(b)]):
        pieces=[(a+(pad if a>0 else 0),b-(pad if b<duration else 0))]
        for x,y in protect:
            nxt=[]
            for l,r in pieces:
                if y<=l or x>=r: nxt.append((l,r))
                else:
                    if x>l: nxt.append((l,x))
                    if y<r: nxt.append((y,r))
            pieces=nxt
        cuts += [(a,b) for a,b in pieces if b-a>=.35]
    out=[]; cursor=0
    for a,b in merge(cuts):
        if a-cursor>=.04: out.append([round(cursor,6),round(a,6)])
        cursor=b
    if duration-cursor>=.04: out.append([round(cursor,6),round(duration,6)])
    # Nunca transforma um arquivo inteiramente silencioso em vídeo vazio.
    if not out: return [[0, duration]]
    return validate_keeps(out,duration)
def silence(path, duration, audio_index, minimum=.7, threshold=-38):
    if audio_index is None: return []
    p=run([tool('ffmpeg'),'-hide_banner','-nostdin','-i',path,'-map',f'0:{audio_index}','-af',f'silencedetect=noise={threshold}dB:d={minimum}','-vn','-f','null','-'])
    result=[]; start=None
    for m in re.finditer(r'silence_(start|end):\s*(-?\d+(?:\.\d+)?)',p.stderr):
        x=max(0,min(duration,float(m.group(2))))
        if m.group(1)=='start': start=x
        elif start is not None: result.append((start,x)); start=None
    if start is not None: result.append((start,duration))
    return result
def transcribe(path, model, device, language, local_only):
    try: from faster_whisper import WhisperModel
    except ImportError as ex: raise RuntimeError("Instale as dependências: python -m pip install -r requirements.txt") from ex
    kw=dict(device=device,compute_type='int8' if device=='cpu' else 'float16',cpu_threads=min(6,os.cpu_count() or 2),local_files_only=local_only)
    print(f"Transcrevendo {Path(path).name} com modelo local {model}...",file=sys.stderr)
    m=WhisperModel(model,**kw)
    segs,info=m.transcribe(str(path),language=None if language=='auto' else language,beam_size=5,word_timestamps=True,vad_filter=True,vad_parameters={'min_silence_duration_ms':500},condition_on_previous_text=False)
    words=[]
    for s in segs:
        for w in s.words or []:
            if w.word.strip() and w.end>w.start:
                words.append(dict(start=round(float(w.start),6),end=round(float(w.end),6),text=w.word.strip(),probability=round(float(w.probability),3)))
    return words,info.language
def clean_words(words,duration):
    if not isinstance(words,list): raise ValueError("Palavras precisam ser uma lista.")
    out=[]
    for w in words:
        if not isinstance(w,dict) or not finite(w.get('start')) or not finite(w.get('end')) or not isinstance(w.get('text'),str): raise ValueError("Palavra inválida.")
        a,b=max(0,w['start']),min(duration,w['end']); text=w['text'].strip()
        if b>a and text:
            out.append(dict(start=a,end=b,text=text[:500],**({'probability':w['probability']} if finite(w.get('probability')) else {})))
    return sorted(out,key=lambda x:(x['start'],x['end']))
def retime_words(words,keeps):
    result=[]; offset=0
    for a,b in keeps:
        for w in words:
            start,end=max(a,w['start']),min(b,w['end'])
            if end<=start: continue
            # Uma palavra cortada ao meio não vira uma legenda duplicada.
            if end-start<(w['end']-w['start'])*.5: continue
            result.append(dict(start=round(offset+start-a,6),end=round(offset+end-a,6),text=w['text']))
        offset+=b-a
    return result
def output_size(mode,w,h,quality):
    if mode=='vertical': return quality,round(quality*16/9/2)*2
    if mode=='horizontal': return round(quality*16/9/2)*2,quality
    if mode=='square': return quality,quality
    factor=min(quality/min(w,h),1)
    return max(2,int(w*factor)//2*2),max(2,int(h*factor)//2*2)
def ass_escape(text):
    return text.replace('\\','＼').replace('{','｛').replace('}','｝').replace('\r',' ').replace('\n',' ')
def ass_time(sec):
    x=max(0,round(sec*100));h,x=divmod(x,360000);m,x=divmod(x,6000);s,cs=divmod(x,100);return f'{h}:{m:02}:{s:02}.{cs:02}'
def srt_time(sec):
    x=max(0,round(sec*1000));h,x=divmod(x,3600000);m,x=divmod(x,60000);s,ms=divmod(x,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'
def groups(words,limit=4):
    if not words: return []
    g=[]; all_groups=[]
    for w in words:
        text=' '.join(x['text'] for x in g+[w])
        if g and (len(g)>=limit or len(text)>28 or w['start']-g[-1]['end']>.65 or w['end']-g[0]['start']>3.0):
            all_groups.append(g);g=[]
        g.append(w)
        if w['text'].endswith(('.','?','!')): all_groups.append(g);g=[]
    if g: all_groups.append(g)
    return all_groups
def make_subtitles(words,width,height,style):
    font,white,outline,back,active=PRESETS[style]; size=max(24,round(min(width,height)*.063)); margin=max(30,round(height*.14))
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Base,{font},{size},{white},{white},{outline},{back},-1,0,0,0,100,100,0,0,1,{max(2,round(size*.075))},0,2,{round(width*.09)},{round(width*.09)},{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass=[]; srt=[]
    for n,g in enumerate(groups(words),1):
        start=g[0]['start'];end=max(w['end'] for w in g)
        srt.extend([str(n),f'{srt_time(start)} --> {srt_time(end)}',' '.join(w['text'].replace('\n',' ') for w in g),''])
        # Um evento por palavra realça somente a palavra ativa, sem modificar o áudio.
        for i,w in enumerate(g):
            a=w['start']; b=min(g[i+1]['start'],end) if i+1<len(g) else end
            if b<=a: continue
            parts=[]
            for j,z in enumerate(g):
                t=ass_escape(z['text'])
                if i==j: t='{\\c'+active+'}'+t+'{\\c'+white+'}'
                parts.append(t)
            ass.append(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Base,,0,0,0,,{" ".join(parts)}')
    return header+'\n'.join(ass)+'\n','\n'.join(srt)+'\n'
def analyze(args):
    src=Path(args.input).expanduser().resolve(strict=True); out=Path(args.project).resolve()
    if src==out or (out.exists() and not args.overwrite): raise ValueError("Escolha um projeto novo, diferente do vídeo.")
    meta=probe(src); words=[]; lang=args.language
    if meta['audio'] and not args.no_transcribe:
        words,lang=transcribe(src,args.model,args.device,args.language,args.local_only)
    words=clean_words(words,meta['duration'])
    silences=[] if args.keep_pauses else silence(src,meta['duration'],meta['audio_index'],args.min_pause,args.threshold)
    keeps=keeps_from_silence(meta['duration'],silences,args.padding,words)
    project=dict(schema=1,engine=VERSION,source=str(src),source_sha256=sha(src),media=meta,language=lang,words=words,keeps=keeps,
                 detected_silence=[[round(a,6),round(b,6)] for a,b in silences],transcribed=bool(meta['audio'] and not args.no_transcribe),
                 settings=dict(format=args.format,fit='pad',quality=1080,style='clean',captions=True,normalize_audio=False))
    atomic_write(out,json.dumps(project,ensure_ascii=False,indent=2)+'\n',args.overwrite)
    report(project)
def load_project(path):
    p=json.loads(Path(path).read_text(encoding='utf-8'))
    if p.get('schema')!=1: raise ValueError("Projeto incompatível.")
    return p
def report(p):
    d=p['media']['duration'];keeps=validate_keeps(p['keeps'],d); out=sum(b-a for a,b in keeps)
    print(json.dumps(dict(original_seconds=round(d,3),output_seconds=round(out,3),removed_seconds=round(d-out,3),kept_segments=len(keeps),words=len(p['words']),transcribed=p['transcribed']),ensure_ascii=False,indent=2))
def render(args):
    p=load_project(args.project)
    src=Path(args.source or p['source']).expanduser().resolve(strict=True)
    output=Path(args.output).expanduser().resolve()
    if output==src or output==Path(args.project).resolve() or output.suffix.lower()!='.mp4': raise ValueError("Saída deve ser um novo MP4, diferente da origem e do projeto.")
    if output.exists() and not args.overwrite: raise ValueError(f"Saída já existe: {output}")
    if sha(src)!=p['source_sha256']: raise ValueError("O vídeo mudou desde a análise; analise-o novamente.")
    actual=probe(src); keeps=validate_keeps(p['keeps'],actual['duration']); words=retime_words(clean_words(p['words'],actual['duration']),keeps)
    st=p.get('settings',{}); fmt=args.format or st.get('format','original'); fit=args.fit or st.get('fit','pad'); quality=args.quality or st.get('quality',1080); style=args.style or st.get('style','clean')
    if fmt not in ('vertical','horizontal','square','original') or fit not in ('pad','crop') or quality not in (720,1080,2160) or style not in PRESETS: raise ValueError("Configuração de exportação inválida.")
    w,h=output_size(fmt,actual['width'],actual['height'],quality); aud=actual['audio']
    output.parent.mkdir(parents=True,exist_ok=True)
    if args.srt:
        srt=output.with_suffix('.srt')
        if srt.exists() and not args.overwrite: raise ValueError(f"Legenda já existe: {srt}")
    with tempfile.TemporaryDirectory(prefix='video-local-',dir=output.parent) as td:
        td=Path(td); graph=[]
        # Normaliza resolução e SAR antes de concatenar; escolha pad (padrão) ou crop explicitamente.
        if fit=='crop': scale=f'scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h},setsar=1'
        else: scale=f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1'
        for i,(a,b) in enumerate(keeps):
            graph.append(f"[0:{actual['video_index']}]trim=start={a:.6f}:end={b:.6f},setpts=PTS-STARTPTS,{scale},fps=30[v{i}]")
            if aud: graph.append(f"[0:{actual['audio_index']}]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,aresample=48000[a{i}]")
        inputs=''.join(f'[v{i}]'+(f'[a{i}]' if aud else '') for i in range(len(keeps)))
        graph.append(inputs+f'concat=n={len(keeps)}:v=1:a={int(aud)}[video]'+('[audio]' if aud else ''))
        use_caption=words and not args.no_captions and st.get('captions',True)
        sub,srt_text=make_subtitles(words,w,h,style)
        if use_caption:
            (td/'captions.ass').write_text(sub,encoding='utf-8')
            graph.append("[video]subtitles=filename=captions.ass[vout]")
        else: graph.append('[video]null[vout]')
        if aud and (args.normalize or st.get('normalize_audio',False)): graph.append('[audio]loudnorm=I=-16:TP=-1.5:LRA=11[aout]')
        elif aud: graph.append('[audio]anull[aout]')
        # Argumentos estruturados: nenhum comando de shell ou texto livre inserido no filtro.
        (td/'graph.txt').write_text(';\n'.join(graph),encoding='utf-8')
        temp=td/'export.mp4'
        cmd=[tool('ffmpeg'),'-hide_banner','-nostdin','-v','warning','-y','-i',src,'-filter_complex_threads','2','-filter_complex_script','graph.txt','-map','[vout]']
        if aud: cmd+=['-map','[aout]','-c:a','aac','-b:a','192k','-ar','48000']
        cmd+=['-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart','-threads','4',temp]
        print(f"Exportando {w}×{h}, {len(keeps)} trechos...",file=sys.stderr)
        run(cmd,cwd=td)
        check=probe(temp); expected=sum(b-a for a,b in keeps)
        if check['width']!=w or check['height']!=h or abs(check['duration']-expected)>max(.25,0.08*len(keeps)): raise RuntimeError("Exportação divergente do projeto; nenhum arquivo final gravado.")
        if sha(src)!=p['source_sha256']: raise RuntimeError("A origem foi alterada durante a exportação.")
        os.replace(temp,output)
        if args.srt: atomic_write(output.with_suffix('.srt'),srt_text,args.overwrite)
    print(json.dumps(dict(output=str(output),width=w,height=h,duration=check['duration'],captions=bool(use_caption)),ensure_ascii=False))
def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--version',action='version',version=VERSION); sp=parser.add_subparsers(dest='action',required=True)
    a=sp.add_parser('analyze',help='Transcrever e sugerir cortes sem alterar o vídeo.')
    a.add_argument('input');a.add_argument('--project',required=True);a.add_argument('--model',default='small');a.add_argument('--language',default='pt');a.add_argument('--device',choices=['cpu','cuda'],default='cpu')
    a.add_argument('--local-only',action='store_true');a.add_argument('--no-transcribe',action='store_true');a.add_argument('--keep-pauses',action='store_true')
    a.add_argument('--min-pause',type=float,default=.7);a.add_argument('--threshold',type=float,default=-38);a.add_argument('--padding',type=float,default=.15);a.add_argument('--format',choices=['original','vertical','horizontal','square'],default='original');a.add_argument('--overwrite',action='store_true')
    r=sp.add_parser('render',help='Exportar projeto revisado para um novo MP4.')
    r.add_argument('project');r.add_argument('--output',required=True);r.add_argument('--source');r.add_argument('--format',choices=['original','vertical','horizontal','square']);r.add_argument('--fit',choices=['pad','crop']);r.add_argument('--quality',type=int,choices=[720,1080,2160]);r.add_argument('--style',choices=list(PRESETS));r.add_argument('--srt',action='store_true');r.add_argument('--no-captions',action='store_true');r.add_argument('--normalize',action='store_true');r.add_argument('--overwrite',action='store_true')
    q=sp.add_parser('inspect',help='Mostrar duração e quantidade de cortes.');q.add_argument('project')
    args=parser.parse_args()
    try:
        if args.action=='analyze':
            if not (.1<=args.min_pause<=30 and -90<=args.threshold<=-1 and 0<=args.padding<=2): raise ValueError("Parâmetros de silêncio fora da faixa segura.")
            analyze(args)
        elif args.action=='render': render(args)
        else: report(load_project(args.project))
    except (ValueError,RuntimeError,OSError,KeyError,TypeError) as ex:
        print(f"Erro: {ex}",file=sys.stderr); return 1
    return 0
if __name__=='__main__': raise SystemExit(main())
