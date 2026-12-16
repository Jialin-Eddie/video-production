"""Prepare external scenes, fit optional local narration, validate final container."""
from pathlib import Path
import json,os,subprocess as sp,sys,tempfile,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from motionfx.render import render,frame_image
from motionfx.core import Ctx

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def film(args,out):
    path=Path(args.script).resolve()
    spec=json.loads(path.read_text(encoding='utf8'))
    clips=spec['clips']
    if not clips:raise ValueError('分镜不能为空')
    folder=Path(out)
    voice=Path(args.vo).resolve() if args.vo else None
    for c in clips:
        if 'narration' in c:c.setdefault('sub',c['narration'])
        if c.get('src') and not c['src'].startswith('lib:'):
            c['src']=str((path.parent/c['src']).resolve())
            if not Path(c['src']).is_file():raise FileNotFoundError(c['src'])
    fps=spec.get('fps',30)
    if voice:
        streams=[s for s in probe(voice)['streams'] if s['codec_type']=='audio']
        if not streams:raise ValueError('配音文件无音轨')
        seconds=float(streams[0].get('duration') or probe(voice)['format']['duration'])
        factor=seconds/sum(c['dur'] for c in clips)
        for c in clips:
            c['dur']*=factor
            for ev in c.get('events',[]):ev['at']*=factor
        spec['audio']=False
    spec.update(out='film.mp4')
    plan=folder/'film.json'
    if path==plan.resolve():raise ValueError('请选择不同于输入脚本的输出目录')
    w,h=spec.get('size',[1920,1080])
    ctx=Ctx(w,h,fps,base=str(folder))
    for c in clips:
        for t in [0]+[ev['at'] for ev in c.get('events',[])]:
            frame_image(ctx,dict(clips=[dict(c)]),t)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        p=Path(temp)
        s=p/'plan.json'
        s.write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf8')
        movie=p/'render.mp4'
        render(str(s),str(movie),workers=int(args.workers) or 2)
        if voice:
            final=p/'film.mp4'
            sp.run(['ffmpeg','-loglevel','error','-y','-i',str(movie),'-i',str(voice),
                    '-map','0:v','-map','1:a:0','-c:v','copy','-c:a','aac','-shortest',str(final)],check=True)
            movie=final
        info=probe(movie)
        video=next(x for x in info['streams'] if x['codec_type']=='video')
        if ([video['width'],video['height']]!=[w,h] or
            abs(float(video['duration'])-sum(c['dur'] for c in clips))>1/fps+.01 or
            any(x['codec_type']=='audio' for x in info['streams'])!=bool(voice or spec.get('audio',True))):
            raise ValueError('输出校验失败，请检查帧率、尺寸或音轨')
        movie.replace(folder/'film.mp4')
        s.replace(plan)
        (folder/'probe.json').write_text(json.dumps(info,indent=2))
    print(folder/'film.mp4')
