import math
import numpy as np
import bpy
from mathutils import Vector
from asset import empty,poly_mesh
from materials import linear,Nodes


def simple(name,hex_value,rough,metal=0,emission=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=linear(hex_value)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    for k,val in {"Base Color":linear(hex_value),"Roughness":rough,"Metallic":metal,
                  "Emission Color":linear(hex_value),"Emission Strength":emission}.items():
        bs.inputs[k].default_value=val
    return mat


def area(name,xyz,target,power,width,length,color):
    lamp=bpy.data.lights.new(name,"AREA")
    lamp.shape="RECTANGLE"
    lamp.size,lamp.size_y,lamp.energy=width,length,power
    lamp.color=color
    obj=bpy.data.objects.new(name,lamp)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=xyz
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()


def build(cycle):
    scene=bpy.context.scene
    world=empty("Tunnel world")
    floor=simple("Water film on asphalt","#1c2025",.15,.035)
    g=Nodes(floor.node_tree)
    bs=floor.node_tree.nodes.get("Principled BSDF")
    bs.inputs["IOR"].default_value=1.333
    (bs.inputs.get("Specular IOR Level") or bs.inputs["Specular"]).default_value=.23
    rawcoords=g.node("ShaderNodeTexCoord").outputs["Object"]
    components=g.node("ShaderNodeSeparateXYZ")
    g.set(components.inputs[0],rawcoords)
    # Planar double-angle coordinates are invariant under the sector half-turn.
    # Both the pore pattern and puddle normals meet at the physical loop boundary.
    cx,cy=cycle.meta["checks"]["sector_end_xy_m"]
    qx=g.math("SUBTRACT",components.outputs["X"],cx/2)
    qy=g.math("SUBTRACT",components.outputs["Y"],cy/2)
    x2=g.math("MULTIPLY",qx,qx)
    y2=g.math("MULTIPLY",qy,qy)
    radius=g.math("MAXIMUM",.001,g.math("SQRT",g.math("ADD",x2,y2)))
    folded=g.node("ShaderNodeCombineXYZ")
    g.set(folded.inputs["X"],g.math("DIVIDE",g.math("SUBTRACT",x2,y2),radius))
    g.set(folded.inputs["Y"],g.math("DIVIDE",g.math("MULTIPLY",2.,g.math("MULTIPLY",qx,qy)),radius))
    coords=folded.outputs[0]
    noise=g.node("ShaderNodeTexNoise")
    g.set(noise.inputs[0],coords)
    noise.inputs["Scale"].default_value=.65
    noise.inputs["Detail"].default_value=3.
    g.set(bs.inputs["Roughness"],g.math("ADD",.075,g.math("MULTIPLY",noise.outputs["Fac"],.16)))
    fine=g.node("ShaderNodeTexNoise")
    g.set(fine.inputs[0],coords)
    fine.inputs["Scale"].default_value=155
    bump=g.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value=.00048
    bump.inputs["Strength"].default_value=.18
    g.set(bump.inputs["Height"],fine.outputs[0])
    g.set(bs.inputs["Normal"],bump.outputs[0])
    def obj(name,verts,faces,mat):
        o=bpy.data.objects.new(name,poly_mesh(name,verts,faces,False))
        scene.collection.objects.link(o)
        o.data.materials.append(mat)
        o.parent=world
        return o
    floor_obj=obj("Black wet floor",[(-1600,-1600,-.001),(1600,-1600,-.001),(1600,1600,-.001),(-1600,1600,-.001)],[(0,1,2,3)],floor)
    rng=np.random.default_rng(72491)
    variations=rng.uniform(0,1,(cycle.strips,3))
    vert=[[],[],[]]
    face=[[],[],[]]
    levels=[]
    def quad(layer,base,normal,tangent,u0,u1,v0,v1,z0,z1):
        corners=[(u0,v0,z0),(u1,v0,z0),(u1,v1,z1),(u0,v1,z1)]
        start=len(vert[layer])
        for u,v,z in corners:
            p=base+normal*u+tangent*v
            vert[layer].append((p[0],p[1],z))
        face[layer].append(tuple(range(start,start+4)))
    for index in range(2*cycle.strips):
        # Paired, half-turn-symmetric sectors repeat the seeded pattern at the film boundary.
        xy,heading=cycle.station((index+.42)*cycle.spacing)
        lateral=np.array([math.cos(heading),math.sin(heading)])
        tangent=np.array([-math.sin(heading),math.cos(heading)])
        size,brightness,split=variations[index%cycle.strips]
        for side in [-1,1]:
            lo,hi=sorted((side*(.75+.37*size),side*(2.85+.55*size)))
            quad(0,xy,lateral,tangent,lo,hi,-.055,.055,3.85,3.85)
            levels.append(min(7,int(brightness*8)))
            lo,hi=sorted((side*1.51,side*1.555))
            quad(1,xy,lateral,tangent,lo,hi,-.32,.13+split*.48,.001,.001)
            # Vertical tunnel piers catch occasional rim light in tracking shots.
            lo,hi=sorted((side*3.7,side*3.78))
            quad(2,xy,lateral,tangent,lo,hi,-.12,.12,.015,3.86)
    lampmats=[simple("Strip radiance "+str(i),"#d8e1ea",.24,.12,1.65+.19*i) for i in range(8)]
    strips=obj("Overhead luminaires",vert[0],face[0],lampmats[0])
    for mat in lampmats[1:]:
        strips.data.materials.append(mat)
    strips.data.polygons.foreach_set("material_index",np.array(levels,np.int32))
    # Top camera looks through the canopy. Strips remain visible in reflections and lighting.
    strips.visible_camera=False
    obj("Road witness marks",vert[1],face[1],simple("Road markings","#72767a",.38,.15))
    obj("Tunnel uprights",vert[2],face[2],simple("Graphite steel","#26292c",.28,.65))
    area("Longitudinal key",(-2.7,.35,4.5),(0,.1,.35),1240,1.0,6.2,(1,.98,.96))
    area("Right hard rim",(2.6,-1.1,2.45),(0,-.2,.35),890,.30,5.3,(.88,.94,1.))
    area("Front hard rim",(.7,4.3,1.85),(0,.4,.35),690,2.75,.41,(1.,.96,.9))
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.22,.245,.27,1)
    bg.inputs[1].default_value=.19
    return world
