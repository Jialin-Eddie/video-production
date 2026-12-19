"""Render complete anonymous alternatives. Keep key.json away from reviewers."""
import argparse,json,subprocess,sys,secrets
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('story',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--revision',type=Path,help='A corrected story. Compare to the first argument, the earlier winner.')
    ap.add_argument('--ablate',action='store_true',help='also include isolated color and shape changes')
    ap.add_argument('--baseline',type=Path,help='include baseline story in revision round')
    args=ap.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from motionfx.choices import CANDIDATES
    if args.baseline and not args.revision:ap.error('--baseline requires --revision')
    if args.ablate and args.revision:ap.error('--ablate is for the first round')
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    blind=out/'blind';blind.mkdir()
    jobs=[]
    if args.revision:jobs=[('winner',args.story),('revision',args.revision)]
    else:jobs=[(a,args.story) for a in CANDIDATES+(('color','shape') if args.ablate else ())]
    if args.baseline:jobs.append(('original',args.baseline))
    secrets.SystemRandom().shuffle(jobs)
    key={}
    for code,(name,path) in zip('ABCDEFG',jobs):
        s=json.loads(path.read_text(encoding='utf-8'))
        for c in s['clips']:
            if c.get('src'):c['src']=str((path.resolve().parent/c['src']).resolve())
            if args.revision:continue
            if c['type']=='chart' and (c.get('explain') or
                    (len(c.get('values',[]))>4 and c.get('theme',s.get('theme'))!='classic')):
                c['study']=name
        if not args.revision and not any(c.get('study')==name for c in s['clips']):
            ap.error('需要 gap、bridge、scale 或 5–8 项非 classic 排名图')
        target=out/(code+'.json')
        target.write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
        subprocess.run([sys.executable,Path(__file__).resolve().parents[1]/'make.py','render',target,blind/(code+'.mp4')],check=True)
        key[code]=name
    (out/'key.json').write_text(json.dumps(key))
if __name__=='__main__':main()
