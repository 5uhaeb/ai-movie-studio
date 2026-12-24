"""Cinematic look test in Blender Cycles: look_test.py SAMPLES RESOLUTION_PERCENT (needs bpy)."""
import bpy,math,random,time,sys
import os; S=os.environ['KRON_WORK'].rstrip('/')+'/'   # holds glb/
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=S+'glb/jake_a.glb'); o=[x for x in sc.objects if x.type=='MESH'][0]
bpy.context.view_layer.update()
from mathutils import Vector
bb=[o.matrix_world@Vector(c) for c in o.bound_box]; lo=min(b.z for b in bb); o.location.z-=lo
for p in o.data.polygons: p.use_smooth=True
m=o.data.materials[0]; nt=m.node_tree; N,L=nt.nodes,nt.links; b=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]; t=[n for n in N if n.type=='TEX_IMAGE'][0]
for l in list(L):
    if l.to_node==b: L.remove(l)
def new(k,**a):
    n=N.new(k); [setattr(n,x,y) for x,y in a.items()]; return n
L.new(t.outputs[0],b.inputs['Base Color'])
h=new('ShaderNodeSeparateColor',mode='HSV'); L.new(t.outputs[0],h.inputs[0])
def ramp(src,a,c,lo=0.,hi=1.):
    r=new('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); r.inputs[1].default_value,r.inputs[2].default_value,r.inputs[3].default_value,r.inputs[4].default_value=a,c,lo,hi; L.new(src,r.inputs[0]); return r.outputs[0]
geo=new('ShaderNodeNewGeometry'); sx=new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'],sx.inputs[0])
body=ramp(sx.outputs['Z'],1.60,1.62,1,0)          # head stays skin and hair
def mul(a,c):
    n=new('ShaderNodeMath',operation='MULTIPLY'); L.new(a,n.inputs[0]); L.new(c,n.inputs[1]); return n.outputs[0]
metal=mul(ramp(h.outputs[1],.55,.8,0,.85),body); L.new(metal,b.inputs['Metallic'])
no=new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=22; no.inputs['Detail'].default_value=8
L.new(ramp(no.outputs[0],.3,.7,.24,.5),b.inputs['Roughness'])
glow=mul(mul(ramp(h.outputs[2],.8,1.),ramp(h.outputs[1],.6,.8)),body)
g2=new('ShaderNodeMath',operation='MULTIPLY'); L.new(glow,g2.inputs[0]); g2.inputs[1].default_value=2.6
L.new(t.outputs[0],b.inputs['Emission Color']); L.new(g2.outputs[0],b.inputs['Emission Strength'])
bu=new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.004; L.new(h.outputs[2],bu.inputs['Height']); L.new(bu.outputs[0],b.inputs['Normal'])
b.inputs['Subsurface Weight'].default_value=0
def mat(n,c,r=.5,e=0,ec=None):
    q=bpy.data.materials.new(n); q.use_nodes=True; p=q.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=r
    if e: p.inputs['Emission Color'].default_value=(*ec,1); p.inputs['Emission Strength'].default_value=e
    return q
# ruined ground: displaced, wet, dark
bpy.ops.mesh.primitive_grid_add(x_subdivisions=250,y_subdivisions=250,size=30,location=(0,8,0)); g=bpy.context.object
tx=bpy.data.textures.new('n','CLOUDS'); tx.noise_scale=.35; tx.noise_depth=5; d=g.modifiers.new('d','DISPLACE'); d.texture=tx; d.strength=.16; d.mid_level=.62
gm=mat('ground',(.02,.017,.015),.25); g.data.materials.append(gm)
random.seed(4)
rock=mat('rock',(.03,.027,.026),.7)
for i in range(46):                                 # broken pillars and rubble
    x=random.uniform(-9,9); y=random.uniform(3,17)
    if abs(x)<1.6 and y<9: continue
    tall=i%4==0; s=random.uniform(.12,.45)
    if tall: bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.42,depth=random.uniform(3,9),location=(x,y+3,1.4),rotation=(random.uniform(-.12,.12),random.uniform(-.12,.12),0))
    else: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=s,location=(x,y,s*.3),rotation=[random.random()*6 for _ in range(3)])
    r=bpy.context.object; dm=r.modifiers.new('d','DISPLACE'); dm.texture=tx; dm.strength=.35*(.5 if tall else s*2); r.data.materials.append(rock)
em=mat('ember',(0,0,0),1,25,(1,.32,.05))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1); e0=bpy.context.object; e0.data.materials.append(em); e0.location=(0,-50,0)
for i in range(170):
    e=e0.copy(); sc.collection.objects.link(e); y=random.uniform(-2.2,7); e.location=(random.uniform(-3,3),y,random.uniform(0,3.2)); k=random.uniform(.0015,.004); e.scale=(k,k,k*random.uniform(1,3)); e.rotation_euler=[random.random()*3 for _ in range(3)]
def area(loc,to,size,pw,c):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=pw; l.color=c; q=bpy.data.objects.new('a',l); q.location=loc; q.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(q)
area((-2.2,-2.6,3.0),(0.2,0,1.5),1.2,210,(1,.80,.62))      # key
area((2.4,2.2,2.6),(0,0,1.3),.9,420,(1,.34,.10))         # fire rim
area((-2.4,2.6,2.8),(0,0,1.4),.8,260,(.32,.52,1))        # cold rim
area((0,-3.5,.7),(0,0,1.),2.5,14,(.6,.7,1))              # fill
area((3,12,1.2),(0,4,1.5),5,900,(1,.27,.06)); area((-6,14,5),(0,3,1.5),5,500,(.25,.42,1))
v=bpy.data.materials.new('fog'); v.use_nodes=True; n2=v.node_tree; n2.nodes.clear(); ou=n2.nodes.new('ShaderNodeOutputMaterial'); pv=n2.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value=.012; pv.inputs['Anisotropy'].default_value=.45; n2.links.new(pv.outputs[0],ou.inputs['Volume'])
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,8,4)); f=bpy.context.object; f.scale=(26,24,9); f.data.materials.append(v)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.012,.018,.035,1)
def cam(loc,to,lens,fs,foc):
    c=bpy.data.cameras.new('c'); c.lens=lens; c.dof.use_dof=True; c.dof.aperture_fstop=fs; c.dof.focus_distance=foc; q=bpy.data.objects.new('c',c); q.location=loc; q.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(q); return q
C={'wide':cam((-.9,-4.3,.95),(-.28,0,1.27),50,1.8,4.25),'close':cam((-.35,-1.9,1.62),(.12,0,1.66),70,1.8,1.86)}
sc.render.engine='CYCLES'; cy=sc.cycles; cy.samples=int(sys.argv[-2]); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.04; cy.use_denoising=True; cy.max_bounces=5; cy.volume_bounces=0; cy.sample_clamp_indirect=4
sc.view_settings.view_transform='AgX'; 
try: sc.view_settings.look='AgX - Medium High Contrast'
except Exception as x: print(x)
sc.render.resolution_x,sc.render.resolution_y=1920,804; sc.render.resolution_percentage=int(sys.argv[-1]); sc.render.threads_mode='FIXED'; sc.render.threads=4
print('dims',[round(x,2) for x in o.dimensions])
for k,q in C.items():
    sc.camera=q; sc.render.filepath=S+f'look_{k}.png'; t0=time.time(); bpy.ops.render.render(write_still=True); print(k,round(time.time()-t0,1),'s',flush=True)
