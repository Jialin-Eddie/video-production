from pathlib import Path
import json,sys,cv2,numpy as np
sys.path.insert(0,sys.argv[1])
from motionfx.core import Ctx
from motionfx.render import frame_image
folder=Path(sys.argv[2]);folder.mkdir(exist_ok=True)
for j in [1,2,3]:
 s=json.loads(Path(f'{j}.json').read_text())
 ctx=Ctx(*s['size'],24)
 frames=[]
 for k,t in enumerate([1.25,3.25,5.25,7.25]):
  a=np.clip(frame_image(ctx,s,t),0,255).astype('uint8')
  cv2.imwrite(str(folder/f'{j}-{k}.png'),a)
  frames.append(cv2.resize(a,(360,640) if j==1 else (640,360),interpolation=cv2.INTER_AREA))
 strip=np.hstack(frames) if j==1 else np.vstack([np.hstack(frames[:2]),np.hstack(frames[2:])])
 cv2.imwrite(str(folder/f'{j}.png'),strip)
