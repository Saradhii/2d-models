"""Step 3. Render a view.  python render.py front out.png [size] [samples] [x0,y0,x1,y1]
view: front, side, back, or an angle in degrees (0 = front, -90 = side, 180 = back)"""
import os,sys,time,math,bpy
H=os.path.dirname(os.path.abspath(__file__));view,out=sys.argv[1:3];res=int(sys.argv[3]) if len(sys.argv)>3 else 1200;spp=int(sys.argv[4]) if len(sys.argv)>4 else 48
ang={'front':0,'side':-90,'back':180}.get(view);ang=float(view) if ang is None else ang
bpy.ops.wm.open_mainfile(filepath=H+'/sloth.blend');sc=bpy.context.scene;t=time.time()
bpy.data.objects['pivot'].rotation_euler=(0,0,math.radians(ang));bpy.data.objects['cam'].location.x=.03 if view=='side' else 0 if view=='back' else .004
sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=6;c.transparent_max_bounces=6;c.sample_clamp_indirect=4
if len(sys.argv)>5: # crop: x0,y0,x1,y1 in 1200-pixel picture units
    a=[float(v)/1200 for v in sys.argv[5].split(',')];r=sc.render;r.use_border=r.use_crop_to_border=True;r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=a[0],a[2],1-a[3],1-a[1]
sc.cycles_curves.shape='RIBBONS' if res<1000 else 'THICK';sc.cycles_curves.subdivisions=2
sc.render.film_transparent=True;sc.render.resolution_x=sc.render.resolution_y=res;sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath=os.path.abspath(out)
bpy.ops.render.render(write_still=True);print('render',view,round(time.time()-t,1),'s')
