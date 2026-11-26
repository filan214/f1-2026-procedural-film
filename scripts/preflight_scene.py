"""MCP builds the render benchmark. The proxy is only used for measuring cost."""
from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
scene = bpy.context.scene
if bpy.data.filepath and Path(bpy.data.filepath).resolve() != ROOT / "renders/preflight/benchmark.blend":
    raise RuntimeError("Use the dedicated project session.")
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)


def material(name, color, roughness, metal):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metal
    return mat


def objmesh(name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    obj["probe"] = True
    return obj


def ring_faces(count, n):
    return [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j)
            for i in range(count-1) for j in range(n)]


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, xyz, target, watts, width, length):
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.size_y, data.energy = "RECTANGLE", width, length, watts
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = xyz
    aim(obj, target)


floor = material("Wet asphalt", (.021, .023, .026), .15, .3)
nodes, links = floor.node_tree.nodes, floor.node_tree.links
noise = nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 1.3
links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs[0])
ramp = nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (.08,.08,.08,1)
ramp.color_ramp.elements[1].color = (.22,.22,.22,1)
links.new(noise.outputs["Fac"], ramp.inputs[0])
links.new(ramp.outputs[0], nodes.get("Principled BSDF").inputs["Roughness"])
bpy.ops.mesh.primitive_plane_add(size=160)
bpy.context.object.name = "Wet floor"
bpy.context.object.data.materials.append(floor)
shell = material("Satin graphite", (.055,.06,.065), .24, .56)
rubber = material("Tyre rubber", (.022,.022,.022), .52, 0)
bpy.ops.mesh.primitive_cube_add(size=1.25, location=(0,0,.625))
bpy.context.object.name = "Cube benchmark"
bpy.context.object.data.materials.append(shell)

# 104,000 polygons on the body, including two triangle fans.
n = 160
v = []
u = np.linspace(0, 1, 651)[1:-1]
for y in u:
    width = np.interp(y, [0,.1,.28,.45,.58,.74,.88,1], [.04,.19,.41,.69,.71,.3,.16,.035])
    height = np.interp(y,[0,.2,.38,.55,.77,1],[.04,.24,.45,.32,.20,.07])
    for a in np.arange(n) * math.tau/n:
        v.append((width*math.cos(a), 5.25*(y-.5), .15 + height*(1+math.sin(a))))
f = ring_faces(len(u), n)
v.extend([(0,-2.625,.19),(0,2.625,.22)])
end = len(u)*n
for j in range(n):
    f.extend([(end,(j+1)%n,j),(end+1,end-n+j,end-n+(j+1)%n)])
objmesh("Proxy body", v, f, shell)
for y, width in [(-1.7,.36),(1.7,.30)]:
    for side in [-1,1]:
        v, f = [], []
        for i in range(96):
            a = math.tau*i/96
            radius = .286+.066*np.sign(math.cos(a))*abs(math.cos(a))**.36
            x = side*(.95-width/2)+width/2*np.sign(math.sin(a))*abs(math.sin(a))**.4
            for j in range(250):
                b = math.tau*j/250
                v.append((x, y+radius*math.cos(b), .352+radius*math.sin(b)))
                f.append((i*250+j,i*250+(j+1)%250,((i+1)%96)*250+(j+1)%250,((i+1)%96)*250+j))
        objmesh(f"Proxy tyre {side} {y}", v,f,rubber)
count = sum(len(o.data.polygons) for o in scene.objects if o.get("probe"))
assert count == 200000, count
area("Key strip",(-2, .3, 4),(0,0,0),720,1.0,6)
area("Right rim",(2.8,-.8,2),(0,0,.3),510,.45,5)
area("Nose rim",(-.2,4,1.7),(0,0,.3),300,2.6,.4)
strip = material("Ceiling strip",(.75,.77,.8),.2,0)
shader = strip.node_tree.nodes.get("Principled BSDF")
shader.inputs["Emission Color"].default_value = (.86,.9,1,1)
shader.inputs["Emission Strength"].default_value = 5
for y in range(-30,31,10):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0,y,4.6))
    strip_obj = bpy.context.object
    strip_obj.scale = (5,.14,1)
    strip_obj.visible_camera = False
    strip_obj.data.materials.append(strip)
bpy.ops.object.camera_add(location=(3.4,5.9,5.5))
scene.camera = bpy.context.object
aim(scene.camera,(0,.15,.23))
scene.camera.data.lens = 44
scene.world.color = (.035,.035,.035)
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1080,1920
scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "16"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.exposure = -1
scene.render.use_motion_blur = True
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = 128
scene.cycles.adaptive_threshold = .03
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "renders/preflight/benchmark.blend"), compress=True)
print(f"Benchmark scene saved. Proxy faces {count:,}.")
