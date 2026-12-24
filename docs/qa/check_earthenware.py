import bpy
from mathutils.bvhtree import BVHTree
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
p=Path(__file__).resolve().parent
bpy.ops.import_scene.gltf(filepath=str(p/'earthenware-jar-surface.glb'))
o=next(x for x in bpy.context.scene.objects if x.type=='MESH')
me=o.data;me.calc_loop_triangles()
verts=[v.co for v in me.vertices];f=[tuple(t.vertices) for t in me.loop_triangles]
tree=BVHTree.FromPolygons(verts,f,all_triangles=True,epsilon=0)
pairs=tree.overlap(tree)
disjoint=[(i,j) for i,j in pairs if i<j and not set(f[i]).intersection(f[j])]
print('ACTUAL_MESH',len(verts),len(f),'BVH_OVERLAP',len(pairs),'NONADJACENT',len(disjoint),disjoint[:12],flush=True)
