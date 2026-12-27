"""Use with the compositor in Blender 4.3. Input is scene-linear, unassociated RGB."""
import json
from pathlib import Path

def connect(tree,image_socket,preset,position=(150,150)):
    cfg=json.loads(Path(preset).read_text(encoding='utf8'))
    gain=cfg['multiply'];bias=cfg['offset']
    if len(gain)!=3 or not all(.4<v<2. for v in gain) or not abs(bias)<=.02:
        raise ValueError('Invalid grade')
    link=image_socket
    for i,(op,coef) in enumerate([('MULTIPLY',gain),
                        ('ADD' if bias>=0 else 'SUBTRACT',[abs(bias)]*3),
                        ('LIGHTEN',[0,0,0])]):
        m=tree.nodes.new('CompositorNodeMixRGB')
        m.blend_type=op
        m.use_clamp=False
        m.use_alpha=False
        m.location=(position[0]+i*213,position[1])
        m.label=op.title()
        m.inputs[0].default_value=1
        m.inputs[2].default_value=(*coef,1.)
        tree.links.new(link,m.inputs[1])
        link=m.outputs[0]
    return link

def trial():
    import bpy,csv
    scene=bpy.context.scene
    scene.use_nodes=True
    scene.render.engine='CYCLES'
    scene.cycles.samples=1
    scene.cycles.use_denoising=False
    scene.render.image_settings.file_format='OPEN_EXR'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='32'
    scene.render.resolution_percentage=100
    tree=scene.node_tree
    out=Path('work/out')
    with open(out/'decisions.csv',newline='') as f:refs=list(csv.DictReader(f))
    for row in [q for q in refs if q['result']=='grade'][:6]:
        sid=row['id']
        tree.nodes.clear()
        src=tree.nodes.new('CompositorNodeImage')
        p=next(Path('work/inputs').glob(sid+'.*'))
        src.image=bpy.data.images.load(str(p.resolve()))
        scene.render.resolution_x,scene.render.resolution_y=src.image.size
        target=tree.nodes.new('CompositorNodeComposite')
        tree.links.new(connect(tree,src.outputs['Image'],out/'blender'/(sid+'.json')),target.inputs[0])
        scene.render.filepath=str((out/('check-'+sid+'.exr')).resolve())
        bpy.ops.render.render(write_still=True)
        print('DONE',sid)
if __name__=='__main__':trial()
