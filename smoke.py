"""Self-contained integration test. Runs from Python, invoking local Blender."""
from pathlib import Path
import tempfile
import subprocess
import sys
import json

HERE=Path(__file__).resolve().parent


def scene(path,key):
    import bpy,scenes
    getattr(scenes,key)()
    sc=bpy.context.scene
    sc.render.resolution_percentage=12
    sc.frame_start=47
    sc.frame_end=51
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def call(args):
    result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if result.returncode:
        print(result.stdout[-2500:])
        raise RuntimeError('Blender job failed')
    return result.stdout


def test(d,key,device):
    path=d/'scene.blend'
    call(['blender','-b','--factory-startup','--python-exit-code','1','-P',str(HERE/'smoke.py'),
          '--',str(path),key])
    args=[sys.executable,str(HERE/'steady.py'),str(path),'--out',str(d/key),
          '--device',device,'--exr','--baseline','--budget','0.65','--fixed-samples','8']
    log=call([*args,'--frames','47-51'])
    assert log.count('TRACED ')==5
    dest=d/key
    settings=json.loads((dest/'settings.json').read_text())
    assert settings['project']==(key=='letter')
    assert settings['cache']==(key=='chamber')
    assert all((dest/f'{i:06}.exr').read_bytes()[:4]==bytes.fromhex('762f3101') for i in range(47,52))
    out=dest/'000049.png'
    data=out.read_bytes()
    log=call([*args,'--frames','47-51'])
    assert 'TRACED ' not in log and 'READY ' not in log
    log=call([*args,'--frames','49','--redo'])
    assert log.count('TRACED ')==1 and out.read_bytes()==data
    print(key,device,'5 frames / 0 repeated / 1 re-traced; PNG matches',flush=True)


if __name__=='__main__':
    if 'bpy' in sys.modules:
        sys.path.insert(0,str(HERE))
        scene(Path(sys.argv[-2]),sys.argv[-1])
    else:
        with tempfile.TemporaryDirectory() as t:
            for key in ['chamber','letter']:
                test(Path(t),key,sys.argv[1] if len(sys.argv)>1 else 'CPU')
