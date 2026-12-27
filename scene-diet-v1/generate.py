"""Build the input cuts, saving a camera file next to every GLB."""
from examples import *
import time


def make(name):
    start=time.perf_counter()
    scene=Set()
    rng.bit_generator.state=np.random.default_rng(71434+NAMES.index(name)).bit_generator.state
    globals()[name](scene)
    OUT.mkdir(exist_ok=True)
    path=OUT/(name+'.glb')
    scene.writer.save(path)
    path.with_suffix('.json').write_text(json.dumps(scene.track,indent=2)+'\n')
    f=File(path)
    print(name,len(f.objects),len(f.doc['meshes']),f.triangles(),path.stat().st_size,time.perf_counter()-start,flush=True)


if __name__=='__main__':
    for name in sys.argv[1:] or NAMES:make(name)
