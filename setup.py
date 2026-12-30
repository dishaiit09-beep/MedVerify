"""Fetch only the three model files. Verify against hashes from the tested run."""
from pathlib import Path
import hashlib,urllib.request,shutil
root=Path(__file__).resolve().parent
(root/'model').mkdir(exist_ok=True)
for line in (root/'hashes.txt').read_text().splitlines():
    expected,name=line.split()
    dest=root/name
    def valid(p):
        with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()==expected
    if dest.exists() and valid(dest):continue
    remote=('onnx/' if dest.suffix=='.onnx' else '')+dest.name
    print('Downloading',remote,flush=True)
    tmp=dest.with_suffix('.part')
    with urllib.request.urlopen('https://huggingface.co/Xenova/nli-deberta-v3-small/resolve/main/'+remote,timeout=180) as r,tmp.open('wb') as f:
        shutil.copyfileobj(r,f)
    if not valid(tmp):raise RuntimeError('Model checksum mismatch. Download stopped.')
    tmp.replace(dest)
print('Model files verified.')
