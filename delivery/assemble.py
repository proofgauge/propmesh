"""Offline reconstruction of the exact split delivery (Python 3.8+ stdlib)."""
import gzip,hashlib,json,pathlib,sys,shutil
here=pathlib.Path(__file__).resolve().parent
manifest=json.loads((here/'manifest.json').read_text(encoding='utf-8'))
out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else here/'jar-delivery').resolve()
if out.exists():
 if not out.is_dir() or any(out.iterdir()):raise SystemExit('Destination must be a new or empty directory: '+str(out))
else:out.mkdir(parents=True)
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
for name,r in manifest['files'].items():
 p=pathlib.PurePosixPath(name)
 if p.is_absolute() or '..' in p.parts:raise RuntimeError('Unsafe file')
 dest=out.joinpath(*p.parts);dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('xb') as target:
  for part in r['parts']:
   pp=pathlib.PurePosixPath(part['name'])
   if pp.is_absolute() or '..' in pp.parts:raise RuntimeError('Unsafe part')
   f=here.joinpath(*pp.parts)
   if f.stat().st_size!=part['bytes'] or sha(f)!=part['sha256']:raise RuntimeError('Bad part: '+str(pp))
   opener=gzip.open if part.get('gzip') else open
   with opener(f,'rb') as source:shutil.copyfileobj(source,target,1024*1024)
 if dest.stat().st_size!=r['bytes'] or sha(dest)!=r['sha256']:raise RuntimeError('Bad reconstructed file: '+name)
print('Assembled and verified',len(manifest['files']),'files in',out)
print('Open jar.blend in Blender 4.3.2 for the retained mixed shader, or import jar.glb for portable geometry.')
