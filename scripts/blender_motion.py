"""Blender 4.x headless, declarative 3D commercial motion scenes.
Run: blender -b -t 4 --python blender_motion.py -- job.json output_dir [--preview]
"""
import argparse,json,math,sys,random
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

def rgba(value):
    if isinstance(value,str):
        h=value.lstrip('#')
        return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))+(1,)
    return tuple(value)+(1,) if len(value)==3 else tuple(value)
def material(name,color,metal=0,rough=.35,emission=0,image=None,transmission=0,ior=1.45):
    m=bpy.data.materials.new(name);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=rgba(color)
    n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
    n.inputs['Emission Color'].default_value=rgba(color);n.inputs['Emission Strength'].default_value=emission
    n.inputs['Transmission Weight'].default_value=transmission
    n.inputs['IOR'].default_value=ior
    if image:
        tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(image),check_existing=True)
        m.node_tree.links.new(tex.outputs['Color'],n.inputs['Base Color'])
        if emission:m.node_tree.links.new(tex.outputs['Color'],n.inputs['Emission Color'])
    return m
def object_material(name,item,default_color,metal=0,rough=.35,emission=0):
    opts=item.get('material',{})
    values={k:float(opts.get(k,v)) for k,v in [('metallic',metal),('roughness',rough),('emission',emission),('transmission',0),('ior',1.45)]}
    if not all(math.isfinite(v) for v in values.values()) or not all(0<=values[k]<=1 for k in ('metallic','roughness','transmission')) or not 0<=values['emission']<=30 or not 1<=values['ior']<=3:
        raise ValueError('Invalid material settings')
    return material(name,opts.get('color',default_color),values['metallic'],values['roughness'],values['emission'],transmission=values['transmission'],ior=values['ior'])

def arc(root,item,fps):
    # Real 3D curve geometry, with optional helical rise and animated stroke end.
    radius=float(item.get('radius',1)); thickness=float(item.get('thickness',.06))
    sweep=float(item.get('sweep',300)); rise=float(item.get('rise',0))
    start=float(item.get('start_angle',0))
    if not all(math.isfinite(v) for v in (radius,thickness,sweep,rise,start)) or not 0<radius<=20 or not 0<thickness<=radius or not 0<abs(sweep)<=1440 or abs(rise)>20:
        raise ValueError('Invalid arc geometry')
    curve=bpy.data.curves.new(item['name']+' curve','CURVE');curve.dimensions='3D'
    curve.resolution_u=16;curve.bevel_depth=thickness;curve.bevel_resolution=5;curve.use_fill_caps=True
    count=max(16,math.ceil(abs(sweep)/3)+1)
    spline=curve.splines.new('POLY');spline.points.add(count-1)
    for i,pt in enumerate(spline.points):
        u=i/(count-1);a=math.radians(start+sweep*u)
        pt.co=(radius*math.cos(a),radius*math.sin(a),rise*(u-.5),1)
    obj=bpy.data.objects.new(item['name']+' arc',curve)
    bpy.context.scene.collection.objects.link(obj);obj.parent=root
    curve.materials.append(object_material(item['name']+' material',item,item.get('color','#FFFFFF'),.2,.25,1))
    # Reveal endpoints are actual trim along the curve geometry.
    for channel in ('trim_start','trim_end'):
        prev=-1
        for k in item.get(channel,[]):
            t=float(k['time']);v=float(k['value'])
            if not math.isfinite(t) or not math.isfinite(v) or t<0 or t<=prev or not 0<=v<=1:raise ValueError('Invalid trim keyframe')
            prev=t
            attr='bevel_factor_start' if channel=='trim_start' else 'bevel_factor_end'
            setattr(curve,attr,v);curve.keyframe_insert(data_path=attr,frame=1+round(t*fps))

def cube(name,size,mat,bevel=.08,parent=None):
    bpy.ops.mesh.primitive_cube_add();o=bpy.context.object;o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if bevel:
        b=o.modifiers.new('Soft edges','BEVEL');b.width=bevel;b.segments=4
        o.modifiers.new('Weighted normal','WEIGHTED_NORMAL')
    o.parent=parent
    return o
def surface(name,size,mat,parent=None):
    bpy.ops.mesh.primitive_plane_add(size=2);o=bpy.context.object;o.name=name
    o.scale=(size[0]/2,size[1]/2,1);o.data.materials.append(mat);o.parent=parent
    return o
def key(obj,frames,fps):
    for k in frames:
        f=1+round(float(k['time'])*fps)
        for prop in ('location','rotation_euler','scale'):
            v=k.get('rotation' if prop=='rotation_euler' else prop)
            if v is not None:
                setattr(obj,prop,[math.radians(x) for x in v] if prop=='rotation_euler' else v)
                obj.keyframe_insert(data_path=prop,frame=f)
def advanced(scene, cam, j, fps):
    dof=j.get('focus')
    if dof:
        cam.data.dof.use_dof=True
        cam.data.dof.aperture_fstop=float(dof.get('fstop',2.8))
        for k in dof['keys']:
            cam.data.dof.focus_distance=float(k['distance'])
            cam.data.dof.keyframe_insert(data_path='focus_distance',frame=1+round(k['time']*fps))
    if j.get('glow'):
        scene.use_nodes=True
        tree=scene.node_tree;tree.nodes.clear()
        src=tree.nodes.new('CompositorNodeRLayers')
        glare=tree.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='HIGH'
        glare.threshold=float(j['glow'].get('threshold',1))
        out=tree.nodes.new('CompositorNodeComposite')
        tree.links.new(src.outputs['Image'],glare.inputs['Image']);tree.links.new(glare.outputs['Image'],out.inputs['Image'])
def morph(obj,item,fps):
    # Same topology deformation: rounded box to a spherical volume.
    if not item.get('morph'):return
    obj.shape_key_add(name='Basis');target=obj.shape_key_add(name='Rounded volume')
    radius=max(v.co.length for v in obj.data.vertices)*.72
    for v in target.data:
        if v.co.length:v.co=v.co.normalized()*radius
    for k in item['morph']:
        target.value=float(k['value']);target.keyframe_insert(data_path='value',frame=1+round(k['time']*fps))
def particles(root,item,fps,duration):
    count=int(item.get('count',24))
    if not 1<=count<=120:raise ValueError('Particle count 1-120')
    rng=random.Random(item.get('seed',42))
    mat=material(item['name']+' particles',item.get('color','#FFFFFF'),emission=1.5)
    radius=float(item.get('radius',.06));spread=float(item.get('spread',2))
    for i in range(count):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=radius)
        o=bpy.context.object;o.parent=root;o.data.materials.append(mat)
        theta=rng.uniform(0,math.tau);r=rng.uniform(.25,spread);z=rng.uniform(-.2,.7)
        start=float(item.get('start',0))+rng.uniform(0,float(item.get('stagger',.3)))
        life=float(item.get('life',1.2));end=start+life
        for t,loc,scale in [(max(0,start-1/fps),(0,0,z),.001),(start,(0,0,z),.02),(start+life*.35,(math.cos(theta)*r*.6,math.sin(theta)*r*.6,z+.25),rng.uniform(.65,1.3)),(end,(math.cos(theta)*r,math.sin(theta)*r,z+.5),.001)]:
            o.location=loc;o.scale=(scale,)*3;f=1+round(t*fps)
            o.keyframe_insert(data_path='location',frame=f);o.keyframe_insert(data_path='scale',frame=f)
def reveal(root,item,fps):
    # Animate a geometric crop plane using a local coordinate shader mask;
    # clip the textured face without changing shell geometry.
    if not item.get('reveal'):return
    faces=[o for o in root.children if o.name.endswith(' image')]
    if not faces:raise ValueError('Reveal requires an image card/device')
    for o in faces:
        m=o.data.materials[0];nt=m.node_tree;n=nt.nodes;links=nt.links
        bs=n.get('Principled BSDF');out=n.get('Material Output')
        coord=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ')
        compare=n.new('ShaderNodeMath');compare.operation='LESS_THAN'
        links.new(coord.outputs['Generated'],sep.inputs[0]);links.new(sep.outputs['X'],compare.inputs[0])
        transparent=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
        links.new(compare.outputs[0],mix.inputs[0]);links.new(transparent.outputs[0],mix.inputs[1]);links.new(bs.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],out.inputs['Surface'])
        for k in item['reveal']:
            compare.inputs[1].default_value=float(k['value']);compare.inputs[1].keyframe_insert(data_path='default_value',frame=1+round(k['time']*fps))
def main(job,out,preview):
    j=json.loads(job.read_text());base=job.resolve().parent
    fps=int(j.get('fps',30));duration=float(j['duration'])
    if not 1<=duration<=60 or not 12<=fps<=60:raise ValueError('Invalid timeline')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8 if preview else int(j.get('samples',32));scene.cycles.use_denoising=bool(j.get('denoise',False))
    scene.render.resolution_x=int(j.get('width',720));scene.render.resolution_y=int(j.get('height',1280))
    scene.render.resolution_percentage=35 if preview else 100
    scene.render.fps=fps;scene.frame_start=1;scene.frame_end=round(duration*fps)
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    if hasattr(scene.render,'use_motion_blur'):scene.render.use_motion_blur=not preview
    scene.world.color=(.18,.18,.18);scene.view_settings.view_transform='AgX'
    floor=material('Backdrop',j.get('background','#183B36'),rough=.55)
    surface('Stage',(200,200),floor).location.z=-.7
    for light in j.get('lights',[{'location':[0,-4,7],'energy':900,'size':5},{'location':[-4,1,5],'energy':700,'size':4},{'location':[4,3,6],'energy':1100,'size':3}]):
        bpy.ops.object.light_add(type='AREA',location=light['location']);o=bpy.context.object
        o.data.energy=light['energy'];o.data.shape='DISK';o.data.size=light['size']
        if 'color' in light:o.data.color=rgba(light['color'])[:3]
        o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
    cam.data.lens=float(j.get('lens',43))
    for k in j['camera']:
        cam.location=k['location']
        direction=(Vector(k.get('target',[0,0,0]))-cam.location).normalized()
        if 'camera_up' in j:
            up=Vector(j['camera_up'])
            right=direction.cross(up)
            if right.length<1e-6:raise ValueError('Camera up must not be parallel to view direction')
            right.normalize();up=right.cross(direction).normalized()
            cam.rotation_euler=Matrix((right,up,-direction)).transposed().to_euler()
        else:
            cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        f=1+round(k['time']*fps);cam.keyframe_insert(data_path='location',frame=f);cam.keyframe_insert(data_path='rotation_euler',frame=f)
    advanced(scene,cam,j,fps)
    for item in j['objects']:
        name=item['name'];kind=item['type'];color=item.get('color','#FFFFFF')
        root=bpy.data.objects.new(name,None);scene.collection.objects.link(root)
        if kind in ('device','card'):
            w,h=item.get('size',[2.5,4.8]);depth=item.get('depth',.13)
            body=cube(name+' body',(w,h,depth),object_material(name+' shell',item,color,.45,.24),min(.09,depth*.45),root)
            if item.get('image'):
                img=(base/item['image']).resolve()
                screen=surface(name+' image',(w*.92,h*.92),material(name+' screen','#FFFFFF',rough=.4,emission=.7,image=img),root);screen.location.z=depth/2+.004
        elif kind=='text':
            bpy.ops.object.text_add();o=bpy.context.object;o.name=name+' lettering';o.parent=root;o.data.body=item['text'];o.data.align_x='CENTER';o.data.align_y='CENTER';o.data.size=item.get('font_size',.35);o.data.extrude=.004
            o.data.materials.append(material(name+' ink',color,emission=.5))
        elif kind=='arc':
            arc(root,item,fps)
        elif kind=='particles':
            particles(root,item,fps,duration)
        elif kind=='morph':
            bpy.ops.mesh.primitive_cube_add();o=bpy.context.object;o.name=name+' morph';o.parent=root
            bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.subdivide(number_cuts=8);bpy.ops.object.mode_set(mode='OBJECT')
            o.data.materials.append(material(name+' surface',color,.25,.25))
            for p in o.data.polygons:p.use_smooth=True
            morph(o,item,fps)
        elif kind=='orb':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=item.get('radius',.25));o=bpy.context.object;o.name=name+' sphere';o.parent=root;o.data.materials.append(object_material(name+' glow',item,color,.2,.15,2))
            for p in o.data.polygons:p.use_smooth=True
        else:raise ValueError('Unsupported object type: '+kind)
        key(root,item['keys'],fps)
        reveal(root,item,fps)
    out.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(out.resolve()/'frame_')
    bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()/'scene.blend'))
    if preview:
        for f in sorted(set([1,scene.frame_end//2,scene.frame_end])):
            scene.frame_set(f);scene.render.filepath=str(out.resolve()/f'preview_{f:04d}.png');bpy.ops.render.render(write_still=True)
    else:bpy.ops.render.render(animation=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];p=argparse.ArgumentParser();p.add_argument('job',type=Path);p.add_argument('out',type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args(args);main(a.job,a.out,a.preview)



