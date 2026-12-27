"""Material supersampling for camera movement in an otherwise fixed set."""
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import passes


def matrices(scene,frame):
    import bpy
    scene.frame_set(frame)
    c=scene.camera
    r=scene.render
    dg=bpy.context.evaluated_depsgraph_get()
    c=c.evaluated_get(dg)
    projection=c.calc_matrix_camera(dg,x=r.resolution_x,y=r.resolution_y,
            scale_x=r.pixel_aspect_x,scale_y=r.pixel_aspect_y)
    return dict(p=np.asarray(projection).tolist(),world=np.asarray(c.matrix_world.normalized()).tolist())


def bake(scene,folder,samples=12):
    import trace
    from time import perf_counter
    start=perf_counter()
    path=Path(folder)/'plate.npz'
    if path.is_file() and path.with_suffix('.json').exists():
        return
    transforms={str(i):matrices(scene,i) for i in range(scene.frame_start,scene.frame_end+1)}
    percent=scene.render.resolution_percentage
    try:
        scene.render.resolution_percentage=int(round(percent*1.6))
        a,cost=trace.render(scene,scene.frame_start,folder,samples,24608,False)
        passes.pack(path,{k:a[k] for k in ('rgb','albedo','normal','index','z')})
    finally:
        scene.render.resolution_percentage=percent
    passes.write_json(path.with_suffix('.json'),dict(anchor=scene.frame_start,frames=transforms,
                    samples=samples,render_s=cost,seconds=perf_counter()-start))


def open_plate(root):
    import json
    path=root/'plate.npz'
    data=passes.load(path)
    data['meta']=json.loads(path.with_suffix('.json').read_text())
    return data


def transfer(data,frame,plate,accepted=None):
    """Project the current camera ray to the fixed view. Integrate the reference
    material footprint; history always requires a depth and orientation match.
    Geometry edges that fail visibility keep the current sample.
    """
    meta=plate['meta']
    a=meta['frames'][str(meta['anchor'])]
    b=meta['frames'][str(frame)]
    inv=np.linalg.inv(b['p']).astype('f')
    pose=(np.linalg.inv(a['world'])@np.array(b['world'])).astype('f')
    matrix=(np.array(a['p'])@pose).astype('f')
    # A texel can straddle a thin bevel. Evaluate parallax in pixels,
    # independent of local surface normal, for coverage of a static set.
    # Re-use the texel footprint only when the projected depth separation
    # remains small compared with a pixel in both axes.
    baseline=np.linalg.inv(pose)[:3,3]
    h,w=data['z'].shape
    sh,sw=plate['z'].shape
    x=2*(np.arange(w,dtype='f')+.5)/w-1
    valid_count=0
    for first in range(0,h,96):
        sl=slice(first,min(first+96,h))
        y=1-2*(np.arange(first,sl.stop,dtype='f')[:,None]+.5)/h
        z=data['z'][sl]
        rx=inv[0,0]*x+inv[0,1]*y+inv[0,3]
        ry=inv[1,0]*x+inv[1,1]*y+inv[1,3]
        rz=inv[2,0]*x+inv[2,1]*y+inv[2,3]
        distance=np.minimum(z,1.e6)/(-rz)
        qx,qy,qz=rx*distance,ry*distance,rz*distance
        def mul(row):
            return row[0]*qx+row[1]*qy+row[2]*qz+row[3]
        expected=-mul(pose[2])
        pz=mul(matrix[3])
        u=(1+mul(matrix[0])/np.maximum(.001,pz))*sw*.5-.5
        v=(1-mul(matrix[1])/np.maximum(.001,pz))*sh*.5-.5
        inside=(u>=0)&(v>=0)&(u<sw-1)&(v<sh-1)&(pz>0)&(z<1.e6)
        ix=np.clip(u,0,sw-2).astype('i4')
        iy=np.clip(v,0,sh-2).astype('i4')
        dx,dy=u-ix,v-iy
        material=np.zeros_like(data['albedo'][sl])
        irradiated=np.zeros_like(material)
        confidence=np.zeros_like(z)
        for i,j in ((0,0),(0,1),(1,0),(1,1)):
            where=(iy+j,ix+i)
            dz=np.abs(plate['z'][where]-expected)
            n=plate['normal'][where]
            same=(dz<.001+.0035*expected)&(np.einsum('ijk,ijk->ij',n,data['normal'][sl])>.975)
            bx=np.abs(baseline[0]+rx*baseline[2])*(w*.5*b['p'][0][0])
            by=np.abs(baseline[1]+ry*baseline[2])*(h*.5*b['p'][1][1])
            separation=np.maximum(bx,by)*dz/(np.maximum(expected,.001)*np.maximum(z,.001))
            coverage=(separation<.36)&(dz<.011*expected)
            ok=inside&(same|coverage)
            coeff=((dx if i else 1-dx)*(dy if j else 1-dy)*ok).astype('f')
            material+=coeff[...,None]*plate['albedo'][where]
            irradiated+=coeff[...,None]*plate['rgb'][where]
            confidence+=coeff
        ok=confidence>.77
        if accepted is not None:
            accepted[sl]=ok
        # If one display pixel projects to nearly one texel, the four
        # texels alone overestimate coverage of the brighter surface.
        # Recover the current primary hit at a weight set by the local
        # horizontal footprint. Leave the plate's irradiance unchanged.
        projected=np.maximum(.025,material[ok]/confidence[ok,None])
        pitch=(sw/w*a['p'][0][0]/b['p'][0][0])*(z[ok]/expected[ok])
        now=np.maximum(.025,data['albedo'][sl][ok])
        influence=.07+.195*np.clip((1.39-pitch)/.20,0,1)
        influence*=np.clip(1-np.mean(np.abs(projected-now),axis=1)/.72,0,1)
        data['factor'][sl][ok]=projected+(now-projected)*influence[:,None]
        # The high-resolution plate contributes its incident light as
        # well. This retains subpixel shadowing of raised print and seams.
        data['light'][sl][ok]=irradiated[ok]/np.maximum(.025*confidence[ok,None],material[ok])
        valid_count+=int(np.count_nonzero(ok))
    return valid_count/(w*h)


def prepare(data,frame,plate,width):
    """Fit the incident light only in tiles with holes in the projection."""
    import fusion
    h,w=data['z'].shape
    use=np.zeros((h,w),bool)
    factor=fusion.responsivity(data['albedo'])
    lit=data['rgb']/factor
    data['factor']=factor
    data['light']=np.empty_like(lit)
    fraction=transfer(data,frame,plate,use)
    if fraction<.95:
        data['light'][~use]=np.maximum(0,fusion.light_model(lit,data,width)[~use])
        return data
    # Align the patch grid globally. One patch of context on each side
    # covers every contributing cell in both shifted fits.
    size=12*width
    for y in range(0,h,size):
        for x in range(0,w,size):
            sl=np.s_[y:y+size,x:x+size]
            missing=~use[sl]
            if not missing.any():
                continue
            x0,y0=max(0,x-width),max(0,y-width)
            extended=np.s_[y0:y+size+width,x0:x+size+width]
            local={k:data[k][extended] for k in ('normal','index')}
            tile=fusion.light_model(lit[extended],local,width)
            tile=tile[y-y0:y-y0+size,x-x0:x-x0+size]
            data['light'][sl][missing]=np.maximum(0,tile[missing])
    return data


if __name__=='__main__':
    import sys,bpy
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import trace
    folder=Path(sys.argv[-1]).resolve()
    sc=bpy.context.scene
    trace.setup(sc,'CPU')
    bake(sc,folder)
