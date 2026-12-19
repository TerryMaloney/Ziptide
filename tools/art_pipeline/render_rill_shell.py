import bpy,math,json,sys,pathlib
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
out=pathlib.Path(sys.argv[-1])
s=bpy.context.scene
colors=[(.74,.85,.84),(.015,.035,.065),(.015,.86,1),(.94,.31,.05),(.12,.24,.31)]
mats=[]
for i,c in enumerate(colors):
 m=bpy.data.materials.new(['Pearl','Lens','Pulse','Copper','Titanium'][i]);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=[.32,.46,.1,.7,.75][i];b.inputs['Roughness'].default_value=.24
 if i==2:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=4
 mats.append(m)
data={'v':[],'n':[],'t':[],'m':[]}
def piece(name,idx,pos,scale,tilt=0,ring=False):
 if ring:bpy.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=6,major_radius=.955,minor_radius=.045)
 else:bpy.ops.mesh.primitive_uv_sphere_add(segments=24 if scale[0]>.25 else 12,ring_count=12 if scale[0]>.25 else 7)
 ob=bpy.context.object;ob.name=name;ob.location=pos;ob.scale=scale;ob.rotation_euler=(math.pi/2 if ring else 0,tilt,0)
 ob.data.materials.append(mats[idx]);bpy.ops.object.shade_smooth()
 bpy.context.view_layer.update();mat=ob.matrix_world;norm=mat.to_3x3().inverted().transposed()
 mesh=ob.data;mesh.calc_loop_triangles()
 first=len(data['v'])//3
 for v in mesh.vertices:
  for key,vec in [('v',mat@v.co),('n',(norm@v.normal).normalized())]:data[key].extend([round(vec.x,5),round(vec.z,5),round(vec.y,5)])
 for tri in mesh.loop_triangles:
  a,b,c=tri.vertices;data['t'].extend([a+first,c+first,b+first]);data['m'].append(idx)
piece('Pressure shell',0,(0,.015,0),(.47,.39,.41))
piece('Visor gasket',4,(0,-.206,.008),(.441,.236,.313))
piece('Visor',1,(0,-.239,.008),(.426,.235,.29))
piece('Halo',3,(0,.18,.035),(.591,.567,.59),ring=True)
piece('Inner corona',2,(0,.174,.035),(.558,.534,.3),ring=True)
for side in [-1,1]:
 def at(x,y,z):return (x*side,y,z)
 piece('Eye',2,at(.147,-.46,.031),(.044,.031,.094),side*.12)
 piece('Glint',0,at(.146,-.484,.063),(.015,.009,.02))
 piece('Cheek',3,at(.264,-.407,-.067),(.05,.018,.014),side*-.23)
 piece('Fin joint',4,at(.452,0,-.023),(.092,.142,.163))
 piece('Fin',0,at(.54,-.045,.03),(.093,.118,.236),side*.28)
 piece('Fin light',2,at(.546,-.153,.055),(.022,.013,.109),side*.28)
 piece('Whisker',3,at(.395,.02,.36),(.038,.052,.192),side*.57)
 piece('Beacon',2,at(.49,.02,.516),(.042,.042,.045))
 piece('Chin',4,at(.16,.02,-.365),(.076,.111,.12),-side*.22)
piece('Core',2,(0,-.179,-.365),(.083,.072,.065))
out.write_text(json.dumps(data,separators=(',',':')))
print('RILL TRIANGLES',len(data['m']),flush=True)
def aim(o):o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(1.2,-4.1,.95))
s.camera=bpy.context.object;aim(s.camera);s.camera.data.lens=81
for pos,power,col in [((-2,-3,4),360,(1,.87,.74)),((3,1,2),480,(.25,.8,1)),((-2,1,-1),170,(.25,.4,1))]:
 bpy.ops.object.light_add(type='AREA',location=pos);l=bpy.context.object;l.data.energy=power;l.data.color=col;l.data.shape='DISK';l.data.size=3;aim(l)
s.world=bpy.data.worlds.new('Deep');s.world.color=(.008,.018,.042)
s.render.engine='CYCLES';s.cycles.samples=24
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.get_devices()
for dev in pref.devices:
 dev.use=dev.type=='OPTIX';print(dev.name,dev.use,flush=True)
s.cycles.device='GPU'
s.render.resolution_x=960;s.render.resolution_y=800;s.render.resolution_percentage=100
s.render.filepath=str(out.with_suffix('.png'));bpy.ops.render.render(write_still=True)
