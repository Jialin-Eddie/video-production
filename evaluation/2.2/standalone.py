"""Rebuild the self-contained offline report from the unmodified evaluation videos."""
from pathlib import Path
import base64, hashlib, re

root = Path(__file__).resolve().parent
def embed(match):
    video = (root / match[0].decode()).read_bytes()
    return b'data:video/mp4;base64,' + base64.b64encode(video)

html, count = re.subn(rb'media/(?:final22|trial22)-[A-X]\.mp4', embed, (root/'index.html').read_bytes())
if count != 48 or hashlib.sha256(html).hexdigest() != 'ddcaabe0791c25a95b777ca7725f974e70606c8b85c248dd8c010a7c7bb8d316':
    raise ValueError("Report differs from the original. Check the video files and index.html.")
Path('Motion-2.2.html').write_bytes(html)
