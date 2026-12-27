"""Compose lossless 2x plates and 4 s H.264 comparisons using Blender's VSE."""
from pathlib import Path
import sys
import json
import tempfile
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fusion as f
import passes

# Source crops use pixel coordinates from the top left of the Cycles result.
# Display one full view and one native-pixel detail in each column.
SHOTS={
    'chamber':('01', 'STONE ROOM', 'Occlusion   /   warm bounce',(606,215),(780,295)),
    'folio':('02','OPEN BOOK', 'Leaf shadows   /   fine type',(355,263),(345,298)),
    'grove':('03','ORCHARD', 'Wind   /   silhouettes',(552,89),(685,136)),
    'letter':('04','LETTER', 'Camera push   /   fine type',(215,372),(264,426))}
INK=(14,23,30)
PEARL=(248,241,218)
TAUPE=(181,193,194)
SEA=(116,226,204)
AMBER=(239,186,110)
W=1920
H=864
ROOT=Path('build').resolve()
OUT=ROOT/'exhibit'


def material(col):
    m=bpy.data.materials.new('ink')
    m.use_nodes=True
    nodes=m.node_tree.nodes
    node=nodes.new('ShaderNodeEmission')
    node.inputs[0].default_value=(*((np.float32(col)/255.)**2.2),1)
    m.node_tree.links.new(node.outputs[0],nodes.get('Material Output').inputs[0])
    return m


def header(key,n,work):
    """Use the font built into Blender. No file fonts or image assets."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    r=s.render
    r.engine='CYCLES'
    s.cycles.samples=6
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    r.resolution_x=W
    r.resolution_y=144
    r.resolution_percentage=100
    s.world=bpy.data.worlds.new('Paper')
    s.world.color=(.00439,.00857,.01298)
    data=bpy.data.cameras.new('Flat')
    camera=bpy.data.objects.new('Camera',data)
    s.collection.objects.link(camera)
    data.type='ORTHO'
    data.ortho_scale=W
    camera.location=(W/2,72,10)
    s.camera=camera

    def label(x,y,words,size,col,space=1.,align='LEFT'):
        t=bpy.data.curves.new('lines',type='FONT')
        t.body=words
        t.space_character=space
        t.size=size
        t.align_y='CENTER'
        t.align_x=align
        obj=bpy.data.objects.new('caption',t)
        s.collection.objects.link(obj)
        obj.location=(x,144-y,0)
        t.materials.append(material(col))

    idx,name,detail,_,_=SHOTS[key]
    for j,(tag,notes,col) in enumerate((
            ('REFERENCE','>120 s   /   frame',PEARL),
            ('CYCLES',f'{n} spp   /   frame',AMBER),
            ('STEADY','1 spp   +   history',SEA))):
        x=640*j
        label(x+24,34,tag,30,col,1.16)
        label(x+614,34,notes,22,TAUPE,1.03,'RIGHT')
        label(x+24,91,'DETAIL',18,col,1.2)
        label(x+614,91,'Native pixels',20,TAUPE,1.04,'RIGHT')
    label(24,130,idx+'     /     '+name,19,PEARL,1.17)
    label(960,130,detail,20,TAUPE,1.03,'CENTER')
    label(1894,130,'1920 x 1080    /    24 FPS',18,PEARL,1.1,'RIGHT')
    file=work/'header.exr'
    r.image_settings.file_format='OPEN_EXR_MULTILAYER'
    r.image_settings.color_depth='32'
    r.image_settings.exr_codec='NONE'
    r.filepath=str(file)
    bpy.ops.render.render(write_still=True)
    img=f.display(passes.unpack(file)[0]['rgb'])
    for j,col in enumerate([PEARL,AMBER,SEA]):
        img[:3,640*j:640*j+640]=col
    return img


def sources(d,i):
    for label in ['hq','ordinary','recon']:
        result=np.load(d/label/f'{i:03}.npy')
        if result.shape!=(1080,1920,3) or result.dtype!=np.uint8:
            raise ValueError('Expected a 1920 x 1080 display-referred RGB8 frame')
        yield result


def compose(d,i,strip):
    x,y=SHOTS[d.name][3]
    frame=np.full((H,W,3),INK,dtype='u1')
    frame[:68]=strip[:68]
    frame[428:476]=strip[68:116]
    frame[836:]=strip[116:]
    for j,src in enumerate(sources(d,i)):
        col=slice(640*j,640*(j+1))
        # Nine equal subpixel areas for the overview only. The second
        # row is a direct copy. The 2x stills also use integral pixels.
        samples=src.reshape(360,3,640,3,3)
        frame[68:428,col]=(samples.sum(axis=(1,3),dtype='u2')+4)//9
        frame[476:836,col]=src[y:y+360,x:x+640]
    frame[835:837,:int(i*W/96)]=SEA
    return frame


def plate(d,strip,frame=49):
    x,y=SHOTS[d.name][4]
    image=np.full((708,1920,3),INK,dtype='u1')
    image[:68]=strip[:68]
    for j,src in enumerate(sources(d,frame)):
        section=src[y:y+320,x:x+320]
        image[68:,640*j:640*j+640]=section.repeat(2,0).repeat(2,1)
    return image


def encode(work,target,length,rate):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.view_settings.view_transform='Standard'
    s.frame_start=1
    s.frame_end=length
    r=s.render
    r.resolution_x=W
    r.resolution_y=H
    r.resolution_percentage=100
    r.fps=24
    r.fps_base=1
    r.use_file_extension=False
    r.use_sequencer=True
    r.use_compositing=False
    r.use_stamp=False
    if hasattr(r,'image_settings') and bpy.app.version[0]<5:
        r.image_settings.file_format='FFMPEG'
    else:
        r.image_settings.media_type='VIDEO'
        r.image_settings.file_format='FFMPEG'
    ff=r.ffmpeg
    ff.format='MPEG4'
    ff.codec='H264'
    ff.constant_rate_factor='NONE'
    ff.video_bitrate=rate
    ff.maxrate=rate+1000
    ff.buffersize=rate*2
    ff.gopsize=24
    ff.audio_codec='NONE'
    r.filepath=str(target)
    editor=s.sequence_editor_create()
    tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
    seq=tracks.new_image('Triptych',str(work/'001.png'),1,1)
    for i in range(2,length+1):
        seq.elements.append(f'{i:03}.png')
    seq.frame_final_duration=length
    if seq.frame_final_end!=length+1:
        raise ValueError('Bad duration')
    if 'FINISHED' not in bpy.ops.render.render(animation=True):
        raise RuntimeError('Blender VSE encode failed')
    if not target.is_file():
        raise RuntimeError(f'No file at {target}')


def build(key,length=96,rate=6400):
    d=ROOT/key
    n=json.loads((d/'bench.json').read_text())['ordinary_spp']
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        work=Path(temp)
        strip=header(key,n,work)
        f.png(OUT/(key+'-2x.png'),plate(d,strip))
        for i in range(1,length+1):
            f.png(work/f'{i:03}.png',compose(d,i,strip))
        encode(work,OUT/(key+'.mp4'),length,rate)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='+',choices=SHOTS)
    p.add_argument('--rate',default=6400,type=int)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    for key in a.names:
        build(key,rate=a.rate)
