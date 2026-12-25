"""One controlled actual 320px A/B of directional abrasion contact on retained clay.
Both renders use same existing midpoint geometry, light, camera, seed, RGB.
This is an authored wear-process hypothesis, not a measured ancient technique.
Args: ROOT OUTPUT_A.png OUTPUT_B.png
"""
from pathlib import Path
import sys, hashlib, ast
args=sys.argv[sys.argv.index('--')+1:]
assert len(args)==3
root=Path(args[0]).resolve();outA=Path(args[1]).resolve();outB=Path(args[2]).resolve()
assert outA.parent==outB.parent and outA.parent.is_dir() and outA!=outB and not outA.exists() and not outB.exists()
p=root/'propmesh-visual-neck-join-midpoint-20261225'/'render_join_midpoint_full.py'
original=p.read_bytes()
assert hashlib.sha256(original).hexdigest()=='8a2207b61b700821f82aec4b376a26eaf65ea7027bca74401660db27276c1122'
s=original.decode('utf-8')
oldcam=root/'propmesh-visual-sparse-curved-substrate-transfer-20261225'/'generated_substrate_transfer_pair.py'
camera_bytes=oldcam.read_bytes()
assert hashlib.sha256(camera_bytes).hexdigest()=='438ce919f9f319213f0ab658757f235816a954b7fc4990328c348f6cc28d19f5'
c=camera_bytes.decode('utf-8')
camera_start="# Actual paired 50 mm curved jar inspection"
camera_end="# B: same actual surface, local physical loss only."
camera=c[c.index(camera_start):c.index(camera_end)]
camera=camera.replace("u0,s0,r0,zc,*_=view_site","u0,s0,r0,zc=contact_site",1)
camera=camera.replace("# The selected site nearest a previously fixed front-center target was chosen\n# using coordinates before render, not sampled from the reference photograph.\n","# The one trial site is fixed before render in authored surface coordinates.\n",1)
a="out=Path(args[1]).resolve()\nsize=int(args[2]) if len(args)>2 else 320\nassert size in (320,640) and out.parent.is_dir() and not out.exists()"
b="out=Path(args[1]).resolve();outB=Path(args[2]).resolve();size=320\nassert len(args)==3 and out!=outB and out.parent.is_dir() and outB.parent.is_dir() and not out.exists() and not outB.exists()"
assert s.count(a)==1;s=s.replace(a,b,1)
marker="assert np.isfinite(hf).all() and np.isfinite(cf).all() and np.isfinite(rf).all()"
assert s.count(marker)==1
contact=r'''
# A swept finite-width hand/contact pad over the convex body. Coordinates in
# old genuinely curved surface arc/circumference; all sizes ours, not measured.
# The old HF is the actual pre-existing sub-mm relief, not rendered brightness.
# No new particles, random dots, hue/colour, AO or shadows. A remains unmodified.
from scipy.ndimage import grey_opening
uc=.25;zc=.118
s0=float(np.interp(zc,zgrid,arc));r0=float(np.interp(s0,arc,rl))
contact_site=(uc,s0,r0,zc)
q_contact,du_contact,dv_contact=localroi(uc,s0,r0,.034)
orig_h=hf[q_contact].copy()
orig_r=rf[q_contact].copy()
dx=2*np.pi*r0/W;dy=pitch_s
# Contact history: a single gently turning swipe, continuous overlap of pad
# footprints, gently varying entrance pressure and exit. Curved reference metric
# comes from the existing mesh only. No photo sampled, no prescribed stain shape.
pressure=np.zeros_like(orig_h)
for t in np.linspace(-1.,1.,41):
 cx=.015*t;cy=.004*t+.004*t*t-.002
 tangent=np.arctan2(.004+.008*t,.015)
 xx=(du_contact-cx)*np.cos(tangent)+(dv_contact-cy)*np.sin(tangent)
 yy=-(du_contact-cx)*np.sin(tangent)+(dv_contact-cy)*np.cos(tangent)
 along=.008;cross=.0065+.0015*(t+1.)*.5
 p=np.maximum(1.-(xx/along)**2-(yy/cross)**2,0.)
 force=.52+.46*np.exp(-((t+.15)/.78)**2)
 pressure=np.maximum(pressure,(force*smooth01(p)).astype(np.float32))
# Abrasion of actual high asperities only. The directional opening is a
# non-increasing tool-reach estimate. The local contact datum preserves
# existing negative pits/grooves; no valley filled, no layer added.
ny=int(np.ceil(.00047/dy));nx=int(np.ceil(.00094/dx))
xx=np.arange(-nx,nx+1)*dx;yy=np.arange(-ny,ny+1)*dy
foot=(xx[None,:]/.00094)**2+(yy[:,None]/.00047)**2<=1.
reached=grey_opening(orig_h,footprint=foot,mode='nearest')
datum=gaussian_filter(orig_h,(.0014/dy,.0019/dx),mode='nearest')
above=np.maximum(orig_h-np.maximum(datum,reached),0.)
remove=pressure*np.minimum(above,.00020)
remove[remove<1.e-9]=0.
wear_h=orig_h-remove
# The existing matte clay can become less rough only where actual relief was
# removed. A local average represents the subpixel asperity loss, not painted
# intensity. This remains a matte-to-matte response, not glazed or white.
asperity_loss=gaussian_filter(remove,(.0006/dy,.0006/dx),mode='nearest')
polish=pressure*smooth01(asperity_loss/.000035)
wear_r=np.maximum(.60,orig_r-.19*polish).astype(np.float32)
wear_r[pressure<=0.]=orig_r[pressure<=0.]
assert np.any(remove>0.) and np.all(wear_h<=orig_h)
assert np.array_equal(wear_h[orig_h<=datum],orig_h[orig_h<=datum])
assert np.array_equal(wear_h[pressure==0.],orig_h[pressure==0.])
assert np.array_equal(wear_r[pressure==0.],orig_r[pressure==0.])
print(json.dumps({'scope':'one swept contact removes only old positive asperities',
 'contact_site_u_z':[uc,zc],'sweep_travel_m':.030,'pad_radius_m':[.008,.0065,.008],
 'removed_texels':int(np.count_nonzero(remove)),
 'maximum_old_height_removal_m':float(remove.max()),
 'all_geometry_and_base_rgb_retained':True,'no_valley_fill_or_photo_data':True,
 'contact_hypothesis_ours_not_archaeological_measurement':True}),flush=True)
'''
s=s.replace(marker,contact+'\n'+marker,1)
m3="# Reproduce the earlier B soft lighting with the same stored camera."
assert s.count(m3)==1
finish=r'''
# B only: local material relief/roughness patch; all base RGB outside AND
# inside patch unchanged. Mesh, supplied normal, heightfield elsewhere,
# illumination, framing, seed are exactly as in A. No added discoloration.
pb=np.empty((HH,W,4),np.float32)
col_img.pixels.foreach_get(pb.ravel())
pb[:,:,3][q_contact]=wear_r
col_img.pixels.foreach_set(pb.ravel());col_img.update()
height_img.pixels.foreach_get(pb.ravel())
for channel in (0,1,2):pb[:,:,channel][q_contact]=(wear_h/.002+.5)
height_img.pixels.foreach_set(pb.ravel());height_img.update()
del pb
bpy.context.view_layer.update()
sc.render.filepath=str(outB);t=time.monotonic();bpy.ops.render.render(write_still=True);assert outB.is_file()
print(json.dumps({'scope':'B actual directional contact abrasion candidate; art HOLD','image':outB.name,
 'sha256':sha(outB),'elapsed_s':time.monotonic()-t,'size':size,
 'same_A_B_camera_and_light':True,'base_rgb_geometry_untouched':True}),flush=True)
'''
s=s[:s.index(m3)]+camera+finish
encoded=s.encode('utf-8');ast.parse(s)
generated=outA.parent/'generated_contact_abrasion_pair.py'
assert not generated.exists()
generated.write_bytes(encoded)
print('exact generated pair source SHA-256',hashlib.sha256(encoded).hexdigest(),flush=True)
exec(compile(s,str(generated),'exec'),{'__name__':'__main__','__file__':str(generated)})
