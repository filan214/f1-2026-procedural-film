import json
from pathlib import Path
import bpy

R = Path(__file__).resolve().parents[1]


def linear(hex_value):
    values = bytes.fromhex(hex_value.lstrip("#"))
    return tuple(x/3294.6 if x<=10 else ((x/255+.055)/1.055)**2.4 for x in values)+(1.,)


class Nodes:
    def __init__(self, tree):
        self.tree = tree

    def node(self, kind, label=""):
        n = self.tree.nodes.new(kind)
        n.label = label
        return n

    def set(self, inp, value):
        if isinstance(value,bpy.types.NodeSocket):
            self.tree.links.new(value,inp)
        else:
            inp.default_value = value

    def math(self, op, a, b=0):
        n = self.node("ShaderNodeMath")
        n.operation = op
        self.set(n.inputs[0],a)
        self.set(n.inputs[1],b)
        return n.outputs[0]

    def mix(self,factor,a,b):
        n = self.node("ShaderNodeMixShader")
        for inp,val in zip(n.inputs,(factor,a,b)):
            self.set(inp,val)
        return n.outputs[0]

    def attr(self,key):
        n = self.node("ShaderNodeAttribute",key)
        n.attribute_type, n.attribute_name = "OBJECT",key
        return n.outputs["Fac"]

    def ramp(self, value, points):
        n = self.node("ShaderNodeValToRGB")
        r = n.color_ramp
        r.interpolation = "LINEAR"
        for i,(position,color) in enumerate(points):
            e = r.elements[0] if i==0 else r.elements[-1] if i==len(points)-1 else r.elements.new(position)
            e.position, e.color = position,linear(color)
        self.set(n.inputs[0],value)
        return n.outputs[0]


def make_switch():
    tree = bpy.data.node_groups.new("ModeSwitch", "ShaderNodeTree")
    tree.interface.new_socket(name="Surface",in_out="INPUT",socket_type="NodeSocketShader")
    mask_socket=tree.interface.new_socket(name="Field mask",in_out="INPUT",socket_type="NodeSocketFloat")
    mask_socket.default_value=1.
    tree.interface.new_socket(name="Surface",in_out="OUTPUT",socket_type="NodeSocketShader")
    g = Nodes(tree)
    inputs=g.node("NodeGroupInput")
    base=inputs.outputs["Surface"]
    out = g.node("NodeGroupOutput")
    st,v,onpath = (g.attr(key) for key in ("st","field_v","onpath"))
    position = g.node("ShaderNodeNewGeometry").outputs["Position"]
    separate = g.node("ShaderNodeSeparateXYZ")
    g.set(separate.inputs[0],position)
    section = g.math("SUBTRACT",separate.outputs["Y"],g.attr("laser_y"))
    beyond = g.math("GREATER_THAN",section,0)
    edge = g.math("LESS_THAN",g.math("ABSOLUTE",section),.009)
    transparent = g.node("ShaderNodeBsdfTransparent").outputs[0]
    white = g.node("ShaderNodeEmission","Section intersection")
    white.inputs[1].default_value = 2.8
    cut = g.mix(beyond,g.mix(edge,base,white.outputs[0]),transparent)
    cut = g.mix(g.attr("laser_alpha"),base,cut)
    palette = json.loads((R/"sim/palette.json").read_text())["stops"]
    color = g.ramp(g.math("MULTIPLY",g.math("ADD",v,1),.5),[(.5*(v0+1),c) for v0,c in palette])
    power = g.node("ShaderNodeEmission","ERS power at the DC bus")
    g.set(power.inputs[0],color)
    magnitude = g.math("ABSOLUTE",v)
    g.set(power.inputs[1],g.math("MULTIPLY",g.math("POWER",magnitude,.65),3.2))
    addition = g.node("ShaderNodeAddShader")
    g.set(addition.inputs[0],base)
    g.set(addition.inputs[1],power.outputs[0])
    visible = g.math("MULTIPLY",inputs.outputs["Field mask"],g.math("MULTIPLY",onpath,g.math("GREATER_THAN",magnitude,.06)))
    ghost = g.mix(g.attr("field_transparency"),base,transparent)
    field = g.mix(visible,ghost,addition.outputs[0])
    mode = g.mix(g.math("GREATER_THAN",st,.5),base,cut)
    g.set(out.inputs[0],g.mix(g.math("GREATER_THAN",st,1.5),mode,field))
    return tree


def twill(g,bs):
    xyz = g.node("ShaderNodeSeparateXYZ")
    g.set(xyz.inputs[0],g.node("ShaderNodeTexCoord").outputs["Object"])
    # Bias-cut 2-over/2-under tow. Coordinates are in metres.
    x,y,z = xyz.outputs
    a = g.math("MULTIPLY",g.math("ADD",g.math("ADD",x,y),g.math("MULTIPLY",z,.6)),400.)
    b = g.math("MULTIPLY",g.math("ADD",g.math("SUBTRACT",x,y),g.math("MULTIPLY",z,.82)),400.)
    crossings = g.math("FLOORED_MODULO",g.math("ADD",g.math("FLOOR",a),g.math("FLOOR",b)),4.)
    warp = g.math("LESS_THAN",crossings,2.)
    phase = g.math("ADD",g.math("MULTIPLY",warp,a),g.math("MULTIPLY",g.math("SUBTRACT",1,warp),b))
    tow = g.math("MULTIPLY",g.math("ADD",g.math("COSINE",g.math("MULTIPLY",phase,6.2831853)),1.),.5)
    shade = g.math("ADD",g.math("MULTIPLY",warp,.40),g.math("MULTIPLY",tow,.6))
    g.set(bs.inputs["Base Color"],g.ramp(shade,[(0,"#232629"),(1,"#404447")]))
    bump = g.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .16
    bump.inputs["Distance"].default_value = .00004
    g.set(bump.inputs["Height"],tow)
    g.set(bs.inputs["Normal"],bump.outputs[0])
    bs.inputs["Coat Weight"].default_value=.43
    bs.inputs["Coat Roughness"].default_value=.24
    (bs.inputs.get("Anisotropic") or bs.inputs["Anisotropic IOR Level"]).default_value=.28


def make_materials():
    lib = {
        "carbon":("#373a3d",.27,.36), "carbon_edge":("#484c4e",.37,.31),
        "satin":("#25292c",.34,.28), "rubber":("#242527",.63,0),
        "titanium":("#a1a2a3",.28,.91),"metal":("#8b8d91",.28,.86),
        "visor":("#363b44",.13,.83),"helmet":("#b9bbbd",.24,.38),
        "cloth":("#302f31",.80,0),"foam":("#28292a",.86,0),
        "brake":("#5a5650",.40,.35),"brake_rear":("#534f4a",.42,.32),
        "cable":("#66594c",.40,.12),"exhaust":("#857669",.28,.87),
        "radiator":("#697279",.42,.8),"dark":("#17191b",.48,.15),"lens":("#6b6968",.16,.50)
    }
    group=make_switch()
    mats={}
    for key,(ink,rough,metal) in lib.items():
        m=bpy.data.materials.new(key)
        m.diffuse_color = linear(ink)
        m.use_nodes=True
        g=Nodes(m.node_tree)
        bs=m.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value=linear(ink)
        bs.inputs["Metallic"].default_value=metal
        bs.inputs["Roughness"].default_value=rough
        if key=="carbon":
            twill(g,bs)
        if key=="exhaust":
            noise=g.node("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value=4.8
            g.set(bs.inputs["Base Color"],g.ramp(noise.outputs[0],[(0,"#77695c"),(.43,"#9f8669"),(.58,"#626278"),(.8,"#707278"),(1,"#88827b")]))
        if key=="brake":
            bb=g.node("ShaderNodeBlackbody")
            kelvin=g.math("ADD",g.attr("disc_c"),273.15)
            g.set(bb.inputs[0],kelvin)
            g.set(bs.inputs["Emission Color"],bb.outputs[0])
            # Planck radiance at 650 nm relative to 1200 K, fixed exposure.
            expo=g.math("MULTIPLY",22135,g.math("SUBTRACT",1/1200,g.math("DIVIDE",1,kelvin)))
            g.set(bs.inputs["Emission Strength"],g.math("MULTIPLY",4.,g.math("EXPONENT",expo)))
        switch=g.node("ShaderNodeGroup")
        switch.node_tree=group
        if key=="rubber":
            # The energy glyph follows a narrow band on the wheel shoulder.
            # The unmarked tread keeps its natural diffuse shape and rolling blur.
            xyz=g.node("ShaderNodeSeparateXYZ")
            g.set(xyz.inputs[0],g.node("ShaderNodeTexCoord").outputs["Object"])
            lateral=g.math("ABSOLUTE",xyz.outputs["X"])
            band=g.math("LESS_THAN",g.math("ABSOLUTE",g.math("SUBTRACT",lateral,.915)),.010)
            g.set(switch.inputs["Field mask"],band)
        g.set(switch.inputs[0],bs.outputs[0])
        g.set(m.node_tree.nodes.get("Material Output").inputs["Surface"],switch.outputs[0])
        mats[key]=m
    return mats
