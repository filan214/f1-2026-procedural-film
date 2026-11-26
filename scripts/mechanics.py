"""Mechanical parts B31–B46 and the eleven assemblies at each wheel corner."""

import numpy as np

try:
    from .mechanics_geometry import (TAU, X, Y, Z, unit, basis, ring_surface, lathe, cylinder,
        gear, curve, sweep, tube, ellipsoid, combine, rounded_box, capsule, soft_union,
        surface_nets, box)
except ImportError:
    from mechanics_geometry import (TAU, X, Y, Z, unit, basis, ring_surface, lathe, cylinder,
        gear, curve, sweep, tube, ellipsoid, combine, rounded_box, capsule, soft_union,
        surface_nets, box)


def tyre(wheel, rim_radius, effective):
    half = wheel["section_width_m"]/2
    tread = wheel["tread_width_m"]/2
    lip = wheel["rim_overall_width_ref_m"]/2
    # A broad almost cylindrical tread blends through two distinct shoulder radii.
    right = [(0,effective),(.57*tread,effective-.0002),(.88*tread,effective-.0008),
             (tread,effective-.0026),(tread+.009,effective-.008),
             (half-.006,effective-.023),(half-.0018,.303),(half,.288),
             (half-.0006,.268),(lip+.0008,.253),(lip-.0004,rim_radius-.001),
             (lip-.004,rim_radius-.010),(lip-.010,rim_radius-.015)]
    profile = right[::-1]+[(-x,r) for x,r in right[1:]]
    profile += [(-lip+.015,rim_radius-.008),(-half+.018,.287),
                (-tread+.012,effective-.018),(0,effective-.013),
                (tread-.012,effective-.018),(half-.018,.287),(lip-.015,rim_radius-.008)]
    # Outside runs toward increasing axial coordinate in the lathe parameterization.
    profile = profile[::-1]
    p = np.column_stack((profile, np.zeros(len(profile))))
    p = np.vstack((p[-1], p, p[0], p[1]))
    smooth = curve(p,4)[4:-5,:2]
    return lathe([0,0,0], X, smooth, 512)


def spoke_ring(out, radius):
    pieces = []
    t = np.linspace(0,1,38)
    section = np.arange(40)*TAU/40
    for spoke in range(10):
        angle = TAU*spoke/10 + .12*t - .075*np.sin(t*np.pi)
        radial = np.stack((t*0,np.cos(angle),np.sin(angle)),axis=-1)
        tangential = np.stack((t*0,-np.sin(angle),np.cos(angle)),axis=-1)
        r = .045+(radius-.057)*t
        mid = (out-.043+.017*np.cos(t*np.pi*1.4)+.024*t*t)[:,None]*X+r[:,None]*radial
        width = .010 + .012*(1-t)**3 + .012*t**4
        depth = .007+.009*(1-t)**2+.008*t*t
        def signed_power(v,p): return np.sign(v)*np.abs(v)**p
        c, s = signed_power(np.cos(section),.55), signed_power(np.sin(section),.60)
        rings = mid[:,None]+(depth[:,None]*c)[:,:,None]*X + (width[:,None]*s)[:,:,None]*tangential[:,None]
        # Ring normal X cross tangential points inwards, hence invert the section order.
        pieces.append(ring_surface(rings[:,::-1]))
    return combine(pieces)


def drilled_plate(centre_x, inside, outside, thickness, spokes=66, rows=3, edge_steps=8):
    """Quad patches join a through-hole to the four edges of every polar tile."""
    q = np.linspace(-1,1,edge_steps,endpoint=False)
    u = np.concatenate((q,q*0+1,-q,q*0-1))
    v = np.concatenate((q*0-1,q,q*0+1,-q))
    phase = np.arctan2(v,u)
    row, col = np.indices((rows,spokes))
    row,col = row.ravel()[:,None],col.ravel()[:,None]
    r0 = inside+(row+.5)*(outside-inside)/rows
    # Equal curvature on adjoining tile boundaries keeps the radial spirals continuous.
    def point(rad, theta, axial):
        rad,theta,axial = np.broadcast_arrays(rad, theta, axial)
        theta = theta + .11*(rad-inside)/(outside-inside)
        return np.stack((axial, rad*np.cos(theta), rad*np.sin(theta)),axis=-1)
    dtheta = TAU/spokes
    tile_edge = point(r0+v*(outside-inside)/(2*rows),(col+.5+.5*u)*dtheta,0)
    hole_radius = .0027
    hole_offset = .16*np.sin((col % 3)*TAU/3)
    def hole(offset, axial):
        r = r0 + hole_offset*(outside-inside)/rows + np.sin(phase)*(hole_radius+offset)
        theta = (col+.5)*dtheta+np.cos(phase)*(hole_radius+offset)/r0
        return point(r, theta, axial)
    left,right = centre_x-thickness/2, centre_x+thickness/2
    layers = np.stack((tile_edge+right*X, hole(.00048,right),hole(0,right-.0006),
                       hole(0,left+.0006),hole(.00048,left),tile_edge+left*X),axis=1)
    cells, rings, n, _ = layers.shape
    i = np.arange(cells,dtype=np.int32)[:,None,None] * rings*n
    j = np.arange(rings-1,dtype=np.int32)[None,:,None]*n
    k = np.arange(n,dtype=np.int32)[None,None,:]
    kk = (k+1)%n
    faces = np.stack((i+j+k,i+j+n+k,i+j+n+kk,i+j+kk),axis=-1).reshape(-1,4)
    verts = layers.reshape(-1,3).astype(np.float32)
    # The tiles share positions on their radial and angular boundaries; weld those seams.
    boundary = []
    for row_id, section_id in ((0,0),(rows-1,2)):
        cell = (np.arange(spokes)+row_id*spokes)[:,None] * rings*n
        segment = np.arange(edge_steps)[None,:]+section_id*edge_steps
        nxt = (segment+1)%n
        boundary.append(np.stack((cell+segment,cell+nxt,cell+nxt+(rings-1)*n,
                                  cell+segment+(rings-1)*n),axis=-1).reshape(-1,4))
    faces = np.vstack((faces,*boundary))
    _, unique, remap = np.unique(np.round(verts,7),axis=0,return_index=True,return_inverse=True)
    return verts[unique],remap.ravel()[faces].astype(np.int32)


def rotor_vanes(cx, r0, r1, thickness):
    pieces = []
    t = np.linspace(0,1,14)
    for n in range(62):
        a = n*TAU/62 + .15*t*t
        r = r0+(r1-r0)*t
        along = np.stack((t*0,r*np.cos(a),r*np.sin(a)),axis=1) + cx*X
        tang = np.stack((t*0,-np.sin(a),np.cos(a)),axis=1)
        profile = np.array([[-.8,-1],[-1,-.75],[-1,.75],[-.8,1],[.8,1],[1,.75],[1,-.75],[.8,-1]])
        rings = along[:,None]+profile[None,:,0,None]*thickness*.5*X+profile[None,:,1,None]*.0014*tang[:,None]
        pieces.append(ring_surface(rings))
    return combine(pieces)


def hex_nut(x0, length, outer, inner):
    n = 120
    a = np.arange(n)*TAU/n
    hex_radius = np.cos(np.pi/6)/np.cos((a+np.pi/6)%(np.pi/3)-np.pi/6)
    values = [(0,outer*.93,.45),(.12,outer,1),(.74,outer,1),(.86,outer*.96,.8),
              (1,outer*.83,0),(1,inner*1.14,0),(.9,inner,0),(.08,inner,0),(0,inner*1.06,0)]
    rings = []
    for t,r,k in values:
        radius = r * (1-k+k*hex_radius)
        rings.append(np.stack((a*0+x0+t*length,radius*np.cos(a),radius*np.sin(a)),axis=1))
    return ring_surface(np.asarray(rings),True)


def wishbone(a,b,width,thickness):
    a,b=np.asarray(a),np.asarray(b)
    direction = unit(b-a)
    chord = unit(Y-direction*np.dot(Y,direction))
    normal = np.cross(direction,chord)
    angle = np.arange(56)*TAU/56
    chord_pos = (1-np.cos(angle))/2
    thickness_law = (.2969*np.sqrt(chord_pos)-.126*chord_pos-.3516*chord_pos**2+
                     .2843*chord_pos**3-.1036*chord_pos**4)*np.sign(np.sin(angle))
    t = np.linspace(0,1,34)
    taper = .63+.37*np.sin(np.pi*t)**.55
    section = ((.48-chord_pos)*width)[:,None]*chord + (thickness_law*thickness*5)[:,None]*normal
    rings = a+(b-a)*t[:,None,None] + taper[:,None,None]*section
    return ring_surface(rings)


def caliper(rad, x):
    cy = -.79*rad
    def field(p):
        f = rounded_box(p, [x,cy-.008,.020], [.044,.038,.068], .017)
        for z in (-.045,0,.045):
            f = soft_union(f,capsule(p,[x-.033,cy+.008,z],[x+.033,cy+.008,z],.025),.013)
        slit = rounded_box(p, [x,cy+.033,0], [.022,.040,.086],.005)
        return np.maximum(f,-slit)
    return surface_nets(field,[x-.068,cy-.069,-.091],[x+.068,cy+.062,.104], .0025)


def upright(inner):
    def field(p):
        f = capsule(p,[-inner+.010,0,-.085],[-inner+.026,-.008,.106],.036)
        f = soft_union(f,capsule(p,[-inner+.016,-.010,.040],[-inner+.029,-.078,.018],.021),.011)
        d = p-[-inner+.010,0,0]
        radial = np.linalg.norm(d[:,1:],axis=1)-.072
        boss = np.maximum(radial,np.abs(d[:,0])-.035)
        bore = np.linalg.norm(d[:,1:],axis=1)-.032
        return np.maximum(soft_union(f,boss,.014),-bore)
    return surface_nets(field,[-inner-.040,-.109,-.133],[-inner+.080,.087,.156],.00305)


def duct(inner, rad):
    # Rounded rectangular intake sweeps round the kingpin into the carbon drum.
    shape = np.arange(64)*TAU/64
    def superellipse(a): return np.sign(a)*np.abs(a)**.55
    c,s = superellipse(np.cos(shape)),superellipse(np.sin(shape))
    path = curve([[-inner-.055,.167,.027],[-inner-.046,.105,.022],
                  [-inner-.010,.068,.002],[-inner+.030,.028,-.018]],12)
    t = np.linspace(0,1,len(path))
    w=.024+.013*t
    h=.051-.020*t
    shell = path[:,None] + (w[:,None]*c)[:,:,None]*X + (h[:,None]*s)[:,:,None]*Z
    bore = path[:,None] + ((w-.003)[:,None]*c)[:,:,None]*X + ((h-.003)[:,None]*s)[:,:,None]*Z
    duct_mesh = ring_surface(np.concatenate((shell,bore[::-1])),True)
    drum = lathe([-inner+.008,0,0], X, [(-.010,rad+.027),(-.005,rad+.031),(.016,rad+.031),
                 (.022,rad+.027),(.020,rad+.024),(.001,rad+.024),(-.003,rad-.031),(-.010,rad-.032)],160)
    return combine([duct_mesh,drum])


def corner(ctx, tag):
    front = tag.startswith("F")
    side = -1 if tag.endswith("L") else 1
    axle = "front" if front else "rear"
    w = ctx.d["wheels"][axle]
    cx = w["wheel_centre_x_abs_m"]
    centre = np.array([side*cx,ctx.d[axle+"_axle_y_m"],w["wheel_centre_z_m"]])
    rim = ctx.d["wheels"]["rim_lip_external_diameter_m"]*.5
    eff = ctx.d["wheels"]["effective_rolling_radius_m"][tag]
    outer = w["rim_overall_width_ref_m"]/2
    rad = w["brake_disc_diameter_m"]*.5
    thick = w["brake_disc_thickness_m"]
    rotor = outer-(.135 if front else .158)
    spin = "wheel_"+tag.lower()
    steer = "steer_"+tag.lower()
    def add(num,name,material,mesh,rig="chassis",onpath=None):
        v,f=mesh
        v = v*np.array([side,1,1],np.float32) + centre.astype(np.float32)
        if side < 0: f=f[:,::-1].copy()
        ctx.mesh(tag+" "+name,tag+f"{num:02d}",v,f,material,rig=rig,onpath=onpath)
    add(11,"Slick carcass and rolled shoulders","rubber",tyre(w,rim,eff),spin)
    bead = []
    for sign in (-1,1):
        for r,x in ((.252,outer+.0004),(.255,outer+.0010),(.283,w["section_width_m"]/2-.00004)):
            bead.append(lathe([sign*x,0,0],X,[(-.00025,r-.0007),(0,r-.0009),(.0004,r-.0005),
                             (.00045,r+.0004),(0,r+.0009),(-.00025,r+.0006)][::-1],384))
    add(11,"Sidewall bead mouldings","rubber",combine(bead),spin)
    barrel = [(-outer,.241),(-outer+.001,.246),(-outer+.004,rim),(-outer+.009,rim),
              (-outer+.013,.238),(-outer+.039,.232),(-outer+.045,.215),
              (outer-.065,.212),(outer-.043,.230),(outer-.012,.233),(outer-.011,.242),
              (outer-.007,rim),(outer-.001,rim),(outer,.244),(outer-.001,.234),
              (outer-.015,.226),(outer-.046,.223),(outer-.061,.207),(-outer+.051,.210),
              (-outer+.035,.225),(-outer+.010,.230),(-outer,.233)]
    add(9,"Forged magnesium barrel and bead seats","metal",lathe([0,0,0],X,barrel,288),spin)
    add(9,"Ten swept forged spokes","satin",spoke_ring(outer,rim),spin)
    cover = [(outer-.010,.222),(outer-.005,.235),(outer-.004,.240),(outer-.006,.242),
             (outer-.011,.242),(outer-.016,.223),(outer-.015,.211),(outer-.011,.210)]
    add(9,"Annular outboard fairing","carbon",lathe([0,0,0],X,cover[::-1],320),spin)
    hub = [(outer-.099,.058),(outer-.075,.063),(outer-.056,.061),(outer-.050,.071),
           (outer-.035,.073),(outer-.023,.053),(outer-.020,.040),(outer-.023,.031),(outer-.099,.031)]
    spindle=cylinder([-outer-.024,0,0],[outer-.065,0,0],.034,96,bore=.021)
    add(5,"Drive flange and hub bearing","titanium",combine([lathe([0,0,0],X,hub,160),spindle]),spin)
    add(5,"Forged upright with open bearing and steering lug","satin",upright(outer),steer,0)
    add(5,"Kingpin pivots","titanium",combine([cylinder([-outer+.016,-.003,z-.019],
        [-outer+.016,-.003,z+.019],.012) for z in (-.097,.11)]),steer,0)
    nutx=outer-.037
    add(10,"Centre-lock six-flat wheel nut","titanium",hex_nut(nutx,.026,.043,.0215),spin)
    shaft = lathe([0,0,0],X,[(nutx-.006,.0209),(outer-.006,.0209),(outer-.001,.0204),
                  (outer-.001,.0157),(nutx-.006,.0157)],144)
    theta=np.linspace(0,TAU*5.25,1051)
    path=np.column_stack((outer-.014+.0125*theta/theta[-1],.0211*np.cos(theta),.0211*np.sin(theta)))
    thread=sweep(path,.00085,12,reference=X)
    add(10,"Hollow stub axle and helical thread crest","metal",combine([shaft,thread]),spin)
    r0=rad*.55
    plates=[drilled_plate(rotor+sgn*thick*.335,r0,rad,thick*.31) for sgn in (-1,1)]
    add(7,"Axially drilled carbon friction plates","brake" if front else "brake_rear",combine(plates),spin)
    add(7,"Swept internal cooling vanes","dark",rotor_vanes(rotor,r0,rad-.002,thick*.39),spin)
    bell=[(-.017,.050),(-.013,.068),(-.004,r0+.002),(.001,r0+.002),(.001,r0-.009),
          (-.008,.065),(-.009,.041),(-.017,.041)]
    add(7,"Floating rotor bell","satin",lathe([rotor,0,0],X,bell,180),spin)
    bobbins=[]
    for a in np.arange(12)*TAU/12:
        p=np.array([rotor-.004,(r0-.003)*np.cos(a),(r0-.003)*np.sin(a)])
        bobbins.append(cylinder(p,p+.012*X,.005,36,bore=.0020))
    add(7,"Rotor drive bobbins","titanium",combine(bobbins),spin)
    add(8,"Six-piston bridge caliper","satin",caliper(rad,rotor),steer)
    carriers=[]
    for h in (-.035,.052):
        p=np.array([-outer+.012,-.039,h*.68])
        end=np.array([rotor-.033,-.79*rad,h])
        carriers.append(tube([p,p+[.042,-.018,.003],end+[-.025,0,0],end],.009,24,5))
    add(8,"Caliper carrier and mounting bosses","satin",combine(carriers),steer)
    caps=[]
    for z in (-.045,0,.045):
        for sgn in (-1,1):
            p=np.array([rotor+sgn*.038,-.79*rad+.007,z])
            caps.append(cylinder(p,p+sgn*.008*X,.014,48,bore=.0035))
    add(8,"Opposed piston closures","metal",combine(caps),steer)
    add(8,"Carbon friction pads","dark",combine([box([rotor+s*(thick*.5+.0029),-.78*rad,.004],
        [.0056,.030,.100],.0025) for s in (-1,1)]),steer)
    add(6,"Brake scoop and annular cooling drum","carbon",duct(outer,rad),steer)
    king=-outer+.017
    mounts = []
    for num,z,y1,y2,height in ((1,.108,.24,-.28,.025),(2,-.096,.21,-.27,.008)):
        end=np.array([king,0,z])
        arms=[]
        for index,offset in enumerate((y1,y2)):
            in_x=(.18 if front else .145)-cx
            in_z=z + (height if front else -.017) + (.013 if index==0 else -.008)
            root=np.array([in_x,offset+(0 if front else -.022),in_z])
            arms.append(wishbone(root,end,.069 if num==1 else .077,.021 if num==1 else .023))
            mounts.extend([ellipsoid(root,[.015,.020,.016]),cylinder(root-.020*Z,root+.020*Z,.008,32)])
        add(num,"Upper wishbone blades" if num==1 else "Lower wishbone blades","carbon",combine(arms))
        mounts.extend([ellipsoid(end,[.020,.019,.018]),cylinder(end-.018*Z,end+.018*Z,.008,32)])
        add(num,"Spherical bearings and pickup pins","titanium",combine(mounts))
        mounts=[]
    if front:
        a,b=np.array([king-.010,.010,-.077]),np.array([.145-cx,-.130,.151])
    else:
        a,b=np.array([king-.014,.016,.097]),np.array([.140-cx,.115,-.135])
    rod_name="Pushrod" if front else "Pullrod"
    for num,(a,b),name in ((3,(a,b),rod_name),(4,(np.array([king+.018,-.079,.021]),
          np.array([(.154 if front else .145)-cx,-.185 if front else -.218,.030])),"Track rod" if front else "Toe link")):
        v=b-a
        add(num,name+" tapered shank","carbon",wishbone(a+.045*v,b-.046*v,.038,.017))
        hardware=[]
        for end,other in ((a,b),(b,a)):
            axis=unit(other-end)
            hardware += [ellipsoid(end,[.015,.016,.013]),cylinder(end+.008*axis,end+.049*axis,.008),
                         cylinder(end-.014*Z,end+.014*Z,.0065,32)]
        add(num,name+" spherical rod ends","titanium",combine(hardware))


def frame_mesh(mesh, origin, matrix=None):
    v,f=mesh
    if matrix is not None:
        v = v@np.asarray(matrix,dtype=np.float32)
        if np.linalg.det(matrix)<0:
            f = f[:,::-1].copy()
    return v + np.asarray(origin, dtype=np.float32), f


def bolts(points, axis, radius, height):
    axis=unit(axis)
    _,u,v=basis(axis)
    matrix = np.stack((axis,u,v))
    fastener = hex_nut(0,height,radius,.27*radius)
    return combine([frame_mesh(fastener,p,matrix) for p in points])


def package(ctx):
    pack=ctx.d["power_unit_packaging"]
    def centre(name): return np.array(pack[name]["centre_xyz_m"])
    def size(name): return np.array(pack[name]["size_xyz_m"])
    def add(num,name,mat,mesh):
        ctx.mesh(name,f"B{num:02d}",*mesh,mat)
    tank=centre("fuel_cell")
    h=size("fuel_cell")/2
    def bladder(p):
        q=p.copy()
        q[:,0] *= 1+.14*np.maximum(q[:,2],0)/h[2]
        q[:,1] += .024*(q[:,2]/h[2])**2
        body=rounded_box(q,[0,0,0],h,.044)
        sump=capsule(q,[.037,.018,-h[2]+.04],[.067,-.030,-h[2]+.012],.035)
        return soft_union(body,sump,.011)
    add(31,"Reinforced contoured fuel bladder and collector","rubber",
        frame_mesh(surface_nets(bladder,-h-.055,h+.055,.008),tank))
    cap=tank+[.027,-.025,h[2]-.004]
    add(31,"Fuel access ring and fill valve","satin",combine([
        cylinder(cap,cap+.011*Z,.054,96,bore=.034),cylinder(cap+.003*Z,cap+.020*Z,.038,80),
        cylinder(cap+.019*Z,cap+.033*Z,.016,56,bore=.009)]))
    ring=[cap+np.array([.044*np.cos(a),.044*np.sin(a),.009]) for a in np.arange(10)*TAU/10]
    add(31,"Fuel access cover screws","metal",bolts(ring,Z,.0033,.0025))
    add(31,"Fuel supply and return to rail","cable",combine([
        tube([cap+[.012,-.002,.024],[.104,-.55,.67],[.161,-.62,.55],[.178,-.73,.51]],.0044),
        tube([cap+[-.020,.005,.020],[-.064,-.57,.66],[-.136,-.63,.54],[-.171,-.74,.50]],.0041)]))
    es=centre("energy_store")
    sx,sy,sz=size("energy_store")
    add(32,"Energy store welded enclosure","satin",box(es,[sx,sy,sz],.014,56))
    add(32,"ES lid and perimeter gasket","dark",box(es+[0,0,sz*.49],[sx*.989,sy*.989,.009],.003,58))
    add(32,"ES stamped service panels","metal",combine([box(es+[i*.109,0,sz*.535],
        [.103,sy-.028,.006],.0025) for i in (-1.5,-.5,.5,1.5)]))
    fasteners=[es+[side*(sx*.5-.012),y,sz*.548] for side in (-1,1) for y in np.linspace(-sy*.45,sy*.45,7)]
    add(32,"ES captive lid fasteners","titanium",bolts(fasteners,Z,.0042,.003))
    inv=centre("cu_k_inverter")
    dims=size("cu_k_inverter")
    add(33,"Inverter cast water jacket","satin",box(inv,dims,.013,48))
    rib_profile = []
    for i in np.linspace(-.155,.155,24):
        p=inv+[i,0,dims[2]/2]
        rib_profile.append(tube([p+[0,-.039,-.003],p+[0,-.034,.003],p+[0,.031,.003],
                                  p+[0,.038,-.003]],.0031,12,3))
    add(33,"Inverter cooling ribs","metal",combine(rib_profile))
    add(33,"Inverter service cover bolts","titanium",bolts([inv+[x,y,.064]
        for x in (-.164,0,.164) for y in (-.038,.038)],Z,.0045,.004))
    mgu=centre("mgu_k")
    wires=[]; plugs=[]; grips=[]
    for i in (-1,1):
        a=es+[.178,.03+i*.021,.045]
        b=inv+[.115+i*.016,.031,.060]
        points=[a,a+[.045,0,.004],[.240,-.455+i*.012,.170],[.212,-.497+i*.01,.190],b]
        wires.append(tube(points,.0072,40,10))
        plugs.append(cylinder(a-.005*X,a+.025*X,.0104,48,bore=.005))
        plugs.append(cylinder(b,b+.012*Z,.011,48,bore=.005))
    for i in (-1,0,1):
        a=inv+[-.1+i*.029,-.047,.03]
        b=mgu+[i*.020,.082,.068]
        points=[a,a+[0,-.034,.010],[-.148+i*.021,-.620,.205],
                [-.194+i*.021,-.686,.250],b]
        wires.append(tube(points,.0062,36,11))
        for p,axis in ((a,-Y),(b,Z)):
            grips.append(cylinder(p,p+.017*axis,.009,40))
            plugs.append(cylinder(p+.008*axis,p+.014*axis,.0106,40,bore=.005))
    add(34,"Paired DC feed and three motor phase leads","cable",combine(wires))
    add(34,"HV compression glands","titanium",combine(plugs))
    add(34,"Insulated phase connector bodies","dark",combine(grips))
    mh=size("mgu_k")[1]/2
    profile=[(-mh,.047),(-mh+.008,.065),(-mh+.022,.081),(-mh+.030,.084),
             (mh-.024,.084),(mh-.022,.086),(mh-.014,.086),(mh-.012,.077),(mh-.001,.062),
             (mh,.042),(mh,.024),(-mh,.024)]
    add(35,"Kinetic motor-generator housing","satin",lathe(mgu,Y,profile,180))
    cooling=[]
    for y in np.linspace(-mh+.039,mh-.042,12):
        cooling.append(cylinder(mgu+y*Y,mgu+(y+.0028)*Y,.0857,112,bore=.0822,bevel=.0006))
    for s in (-1,1):
        cooling.append(cylinder(mgu+s*mh*Y,mgu+s*(mh+.008)*Y,.047,96,bore=.024))
    add(35,"Motor jacket hoops and bearing caps","metal",combine(cooling))
    endbolts=[mgu+[.058*np.cos(a),mh-.012,.058*np.sin(a)] for a in np.arange(8)*TAU/8]
    add(35,"Motor end shield fasteners","titanium",bolts(endbolts,Y,.0048,.004))
    crank_z=centre("clutch")[2]
    front_y=centre("v6")[1]+size("v6")[1]/2
    drive_y=front_y-.005
    pin=mgu+np.array([0,drive_y-mgu[1],0]); crank=np.array([0,drive_y,crank_z])
    span=np.linalg.norm((pin-crank)[[0,2]])
    add(36,"MGU reduction pinion and crank transfer wheel","metal",combine([
        gear(pin-.010*Y,pin+.009*Y,span*.36,19,.018),
        gear(crank-.010*Y,crank+.009*Y,span*.69,36,.025),
        cylinder(mgu+.115*Y,pin+.018*Y,.018,96,bore=.0035)]))
    add(36,"Reduction carrier front bridge","satin",tube([pin+.013*Y,pin+[.056,.018,.038],
        crank+[-.044,.022,.018],crank+.015*Y],.012,36))
    engine(ctx,centre,size,add,crank_z)
    cooling_system(ctx,add)
    gearbox(ctx,centre,size,add,crank_z)


def engine(ctx,centre,size,add,crank_z):
    ec=centre("v6")
    ey=ec[1]
    journals=[]
    webs=[]
    pin_positions=np.array([ey+.156,ey,ey-.156])
    phase_angles=np.arange(3)*TAU/3+.2
    crank_axis=np.array([0,ey,crank_z])
    for y,ang in zip(pin_positions,phase_angles):
        throw=np.array([.02665*np.cos(ang),0,.02665*np.sin(ang)])
        c=np.array([0,y,crank_z])
        journals.append(cylinder(c+throw-.046*Y,c+throw+.046*Y,.022,80,bore=.004))
        for s in (-1,1):
            yc=y+s*.051
            def web_field(p):
                rounded=capsule(p,-throw*.83,throw,.038)
                return np.maximum(rounded,np.abs(p[:,1])-.009)
            webs.append(frame_mesh(surface_nets(web_field,[-.078,-.014,-.078],[.078,.014,.078],.0033),
                                   [0,yc,crank_z]))
    intervals=[(ey-.295,ey-.208),(ey-.104,ey-.052),(ey+.052,ey+.104),(ey+.208,ey+.282)]
    for y0,y1 in intervals:
        journals.append(cylinder([0,y0,crank_z],[0,y1,crank_z],.025,96,bore=.007))
    add(37,"Three-throw crankshaft and main journals","metal",combine(journals))
    add(37,"Crank webs and balance cheeks","satin",combine(webs))
    def crankcase(p):
        f=rounded_box(p,[0,0,.045],[.114,.247,.098],.040)
        for s in (-1,1):
            bank_axis=np.array([s,0,1]) / np.sqrt(2)
            tang=np.array([1,0,-s])/np.sqrt(2)
            y=p[:,1]+s*.010
            local=np.column_stack((p@tang,y,p@bank_axis))
            b=rounded_box(local,[0,0,.160],[.074,.232,.087],.021)
            f=soft_union(f,b,.021)
            for cy in (-.147,0,.147):
                radial=np.hypot(local[:,0],local[:,1]-cy)-.040
                cyl=np.maximum(radial,np.maximum(.071-local[:,2],local[:,2]-.31))
                f=np.maximum(f,-cyl)
        main_bore=np.hypot(p[:,0],p[:,2])-.035
        return np.maximum(f,-main_bore)
    bounds=([-.25,-.28,-.082],[.25,.28,.265])
    add(46,"90 degree V6 bored aluminium crankcase","satin",
        frame_mesh(surface_nets(crankcase,*bounds,.0050),crank_axis))
    heads=[]; cam_covers=[]; studs=[]; intake=[]; rail=[]
    exhaust_routes=[]; collars=[]; fuel_rails=[]; ignition=[]
    for s in (-1,1):
        normal=unit([s,0,1]); across=unit([1,0,-s])
        matrix=np.array([across,Y,normal])
        root=crank_axis+[0,s*.010,0]
        head_base=root+normal*.234
        heads.append(frame_mesh(box([0,0,.018],[.151,.468,.041],.012,48),head_base,matrix))
        def cam_field(p):
            top=rounded_box(p,[0,0,.014],[.073,.230,.022],.010)
            for u in (-.034,.034):
                top=soft_union(top,capsule(p,[u,-.202,.027],[u,.202,.027],.022),.006)
            return top
        cam_covers.append(frame_mesh(surface_nets(cam_field,[-.087,-.246,-.022],[.087,.246,.064],.0038),
            head_base+normal*.034,matrix))
        for y in (-.204,-.124,0,.124,.204):
            for x in (-.059,.059):
                studs.append(head_base+x*across+y*Y+.057*normal)
        add(46,("Left" if s<0 else "Right")+" cylinder head fasteners","titanium",
            bolts(studs,normal,.0047,.004))
        studs=[]
        fuel_rails.append(cylinder(root+normal*.270+[-s*.031,-.215,.026],
                                   root+normal*.270+[-s*.031,.215,.026],.007,40,bore=.004))
        for cy in (-.147,0,.147):
            pos=root+cy*Y+normal*.233
            intake.append(tube([pos+[-s*.037,0,.034],pos+[-s*.058,.003,.069],
                                [s*.061,pos[1]-.007,.528],[s*.046,pos[1]-.010,.548]],.019,48,9))
            fuel_rails.append(cylinder(pos+[-s*.037,0,.050],pos+[-s*.021,0,.026],.0065,36))
            ignition.append(cylinder(head_base+cy*Y+normal*.061,head_base+cy*Y+normal*.078,.009,40))
            start=pos+[s*.039,0,-.021]
            # Different bank offsets, bends and collector entry angles preserve three separate primary tubes.
            index=int(round(cy/.147))+1
            start[1]+= .011*s
            exitp=[s*(.052+.017*index),-1.208-s*.018,.473+.014*index]
            route=[start,start+[s*.045,.021-.011*index,-.008],
                   [s*(.283+.016*index),start[1]-.040,.383+.020*index],
                   [s*(.301-index*.016),-1.080-.047*index,.376+.015*index],
                   [s*(.191-index*.017),-1.177-.023*index,.399+.022*index],exitp]
            exhaust_routes.append(tube(route,.0185,48,12))
            collars.append(cylinder(start-.004*s*X,start+.006*s*X,.023,48,bore=.016))
            rail.append(tube([head_base+cy*Y+normal*.079,head_base+cy*Y+normal*.089,
                              head_base+cy*Y-.052*across+normal*.068],.003,24,7))
    add(46,"Twin alloy cylinder heads","metal",combine(heads))
    add(46,"Twin cam covers with cast bearing tunnels","dark",combine(cam_covers))
    add(46,"Six intake trumpets and runners","carbon",combine(intake))
    add(46,"Intake plenum","carbon",frame_mesh(box([0,0,0],[.135,.445,.092],.040,48),[0,ey,.560]))
    add(46,"Coil sticks and loom connectors","dark",combine(ignition))
    add(46,"Engine low-voltage harness","cable",combine(rail))
    add(31,"Fuel injection rails and six injector bodies","metal",combine(fuel_rails))
    add(38,"Six separately bent exhaust primaries","exhaust",combine(exhaust_routes))
    add(38,"Cylinder exhaust port flanges","titanium",combine(collars))
    tc=centre("turbo")
    for off,label,mat,clock in ((-.039,"Turbine scroll","exhaust",-.4),(.043,"Compressor volute","metal",1.8)):
        c=tc+off*Y
        a=np.linspace(0,TAU,183)+clock
        t=np.linspace(0,1,len(a))
        r=.046+.029*t
        path=c+np.column_stack((r*np.cos(a),.008*t,r*np.sin(a)))
        scroll=sweep(path,.019+.014*t,48,reference=Y)
        tail=unit(path[-1]-path[-2])
        flange=cylinder(path[-1]+tail*.004,path[-1]+tail*.013,.034,80,bore=.024)
        add(38,label,mat,combine([scroll,flange,cylinder(c-.026*Y,c+.026*Y,.054,112,bore=.034)]))
    add(38,"Turbo core bearing and turbine shaft","titanium",cylinder(tc-.077*Y,tc+.084*Y,.023,80,bore=.009))
    impeller=[]
    for j in range(11):
        t=np.linspace(0,1,24); a=j*TAU/11+t*.57; r=.010+.027*t
        p=tc+np.column_stack((r*np.cos(a),.078-.021*t,r*np.sin(a)))
        impeller.append(sweep(p,.0013,12,radius2=.004,reference=Y))
    add(38,"Curved compressor impeller blades","titanium",combine(impeller))
    tail=[tc+[0,-.077,0],[0,-1.400,.460],[.012,-1.584,.490],[0,-1.820,.500],[0,-2.04,.530]]
    add(38,"Turbine outlet and rolled open exhaust tip","exhaust",tube(tail,.040,88,15,close_ends=True,inner_fraction=.958))
    end=np.array(tail[-1])
    axis=unit(end-tail[-2])
    add(38,"Exhaust outlet bead","titanium",cylinder(end-.014*axis,end,.042,128,bore=.037,bevel=.0013))


def exchanger(origin,width,height,depth,rows,tilt):
    """Flat liquid tubes alternating with folded aluminium air passages."""
    matrix=np.array([X,[0,np.cos(tilt),-np.sin(tilt)],[0,np.sin(tilt),np.cos(tilt)]])
    stations = np.linspace(-height*.5,height*.5,rows)
    tube_profile=np.array([[0,-.0022],[-depth*.46,-.0022],[-depth*.5,-.0013],[-depth*.5,.0013],
                 [-depth*.46,.0022],[depth*.46,.0022],[depth*.5,.0013],[depth*.5,-.0013],[depth*.46,-.0022]])
    pipes=[]
    for z in stations:
        end=np.stack((tube_profile[:,0]*0+width*.5,tube_profile[:,0],tube_profile[:,1]+z),axis=1)
        pipes.append(ring_surface(np.stack((end-width*X,end))[:,::-1]))
    step=stations[1]-stations[0]
    fin_height=step-.00445
    periods=int(width/.0054)
    x=np.linspace(-width*.496,width*.496,periods*6+1)
    wave=np.arcsin(.96*np.sin(np.linspace(0,TAU*periods,len(x))))/np.arcsin(.96)
    slats=[]
    # A shallow step along the air path forms two folded louvres in every repeat.
    for z in stations[:-1]:
        y=np.array([-.495,-.27,-.20,-.10,.10,.17,.23,.495])*depth
        lift=np.array([0,0,.0007,0,0,.0007,0,0])
        zp=z+step/2+wave*fin_height/2
        xx,yy=np.broadcast_arrays(x[:,None],y[None])
        zz=zp[:,None]+lift[None]
        vs=np.stack((xx,yy,zz),-1).astype(np.float32)
        i=np.arange(len(x)-1,dtype=np.int32)[:,None]*len(y)
        j=np.arange(len(y)-1,dtype=np.int32)[None]
        faces=np.stack((i+j,i+j+len(y),i+j+len(y)+1,i+j+1),-1).reshape(-1,4)
        slats.append((vs.reshape(-1,3),faces))
    tank_meshes=[]
    for s in (-1,1):
        tank_meshes.append(frame_mesh(box([s*(width/2+.007),0,0],[.021,depth+.010,height+.010],.009),
                                       origin,matrix))
    return (frame_mesh(combine(pipes),origin,matrix),frame_mesh(combine(slats),origin,matrix),combine(tank_meshes))


def cooling_system(ctx,add):
    ports=ctx.d["power_unit_packaging"]["radiator_centres_xyz_m"]
    water=[]; fins=[]; tanks=[]; hoses=[]; ferrules=[]
    for p in ports:
        p=np.array(p)
        s=np.sign(p[0])
        a,b,c=exchanger(p,.217,.472,.040,39,.97)
        water.append(a);fins.append(b);tanks.append(c)
        for h in (-1,1):
            end=p+[s*.100,h*.187,h*.119]
            tail=np.array([s*(.200 if h>0 else .235),-.752,.492 if h>0 else .295])
            route=[end,end+[s*.010,-.034,.005],[s*.408,-.558,.38+h*.062],
                   [s*.353,-.626,.373+h*.065],tail]
            hoses.append(tube(route,.0116,32,10))
            axis=unit(tail-route[-2])
            ferrules.append(cylinder(tail-.021*axis,tail, .015,44,bore=.0105))
    a,b,c=exchanger([.251,-.705,.411],.108,.230,.064,23,.38)
    water.append(a);fins.append(b);tanks.append(c)
    add(39,"Twin water radiators and charge cooler flat tube arrays","satin",combine(water))
    add(39,"Brazed folded and louvred exchanger fins","radiator",combine(fins))
    add(39,"Heat exchanger side tanks","metal",combine(tanks))
    smoothpipe=[[[.084,-1.20,.535],[.185,-1.14,.542],[.247,-.98,.512],[.289,-.798,.464]],
                [[.239,-.625,.494],[.189,-.597,.535],[.093,-.650,.565],[.042,-.713,.568]]]
    add(39,"Charge-air elbows and water lines","rubber",combine(hoses+
        [tube(points,.026,48,10) for points in smoothpipe]))
    for route in smoothpipe:
        for a,b in ((route[0],route[1]),(route[-1],route[-2])):
            axis=unit(np.subtract(b,a))
            ferrules.append(cylinder(a+axis*.006,a+axis*.013,.0272,64,bore=.024))
    add(39,"Hose ferrules and charge coupling clamps","titanium",combine(ferrules))
    reservoirs=[]; fittings=[]; drains=[]
    for pos,height,radius in (([.294,-.629,.385],.099,.032),([-.294,-.643,.356],.113,.037)):
        pos=np.array(pos)
        reservoirs.append(lathe(pos,Z,[(-height/2,radius*.65),(-height/2+.006,radius*.86),
            (-height/2+.014,radius),(height/2-.016,radius),(height/2-.007,radius*.86),
            (height/2,radius*.51),(height/2+.012,radius*.48),(height/2+.012,radius*.32),
            (-height/2,radius*.32)],96))
        fittings.append(cylinder(pos+(height/2+.010)*Z,pos+(height/2+.018)*Z,radius*.57,64,bore=.003))
        drains.append(tube([pos-height*.39*Z,pos+[0,-.026,-.062],pos+[0,-.067,-.055],
                            pos+[-np.sign(pos[0])*.074,-.092,-.065]],.006,28))
    add(39,"Coolant header and oil deaeration reservoirs","satin",combine(reservoirs))
    add(39,"Reservoir fill caps","titanium",combine(fittings))
    add(39,"Reservoir return pipes","cable",combine(drains))


def gearbox(ctx,centre,size,add,crank_z):
    cc=centre("clutch")
    discs=[];steels=[]
    for i in range(8):
        p=cc+(-.034+.008*i)*Y
        discs.append(cylinder(p,p+.0033*Y,.075,120,bore=.037,bevel=.0006))
        steels.append(cylinder(p+.0036*Y,p+.0065*Y,.068,120,bore=.032,bevel=.00055))
    add(40,"Eight carbon clutch plates","dark",combine(discs))
    add(40,"Clutch separator discs and thrust bearing","metal",combine(steels+
        [cylinder(cc+.031*Y,cc+.043*Y,.054,96,bore=.026)]))
    cage=[]
    for a in np.arange(12)*TAU/12:
        radial=np.cos(a)*X+np.sin(a)*Z
        tangential=-np.sin(a)*X+np.cos(a)*Z
        p=cc+.075*radial
        cage.append(frame_mesh(box([0,0,0],[.008,.071,.012],.0028),p,np.stack((radial,Y,tangential))))
    add(40,"Open clutch basket and input quill","titanium",combine(cage+[
        cylinder(cc-.042*Y,cc-.034*Y,.079,112,bore=.030),
        cylinder(cc-.075*Y,cc+.045*Y,.029,96,bore=.016)]))
    gc=centre("gearbox"); gh=size("gearbox")/2
    def case(p):
        t=np.clip((p[:,1]+gh[1])/(2*gh[1]),0,1)
        q=p.copy()
        q[:,0]/=.57+.40*np.sin(np.pi*t)**.75+.13*t
        q[:,2]-=.021*np.sin(t*np.pi)
        outer=rounded_box(q,[0,0,-.014],[gh[0]*.94,gh[1],gh[2]*.80],.065)
        inside=rounded_box(q,[0,.001,-.014],[gh[0]*.94-.011,gh[1]-.016,gh[2]*.80-.013],.054)
        housing=np.maximum(outer,-inside)
        # An inspection aperture on the top is closed by its removable ribbed service plate.
        lid=rounded_box(p,[0,.007,.157],[.081,.173,.065],.030)
        housing=np.maximum(housing,-lid)
        for s in (-1,1):
            r=np.hypot(p[:,1]+.154,p[:,2]-.036)
            sleeve=np.abs(s*p[:,0]-.131)-.038
            radial=np.abs(r-.0645)-.0125
            edge=.004
            enddist=sleeve+edge
            sidedist=radial+edge
            boss=np.hypot(np.maximum(enddist,0),np.maximum(sidedist,0))
            boss+=np.minimum(np.maximum(enddist,sidedist),0)-edge
            housing=soft_union(housing,boss,.010)
        return housing
    dims=gh+[.034,.025,.033]
    add(41,"Structural gearbox casing with bearing bosses","satin",frame_mesh(
        surface_nets(case,-dims,dims,.0062),gc))
    add(41,"Gear inspection cover","dark",box(gc+[0,.006,.137],[.176,.366,.019],.009))
    y_range=np.linspace(-1.303,-1.574,8)
    first=[]; second=[];dogs=[]
    main=np.array([-.043,0,crank_z+.007])
    counter=np.array([.037,0,crank_z+.065])
    distance=np.linalg.norm((main-counter)[[0,2]])
    for i,y in enumerate(y_range):
        teeth1=17+i*2
        teeth2=47-teeth1
        r1=distance*teeth1/47*1.05
        r2=distance*teeth2/47*1.05
        first.append(gear(main+(y-.009)*Y,main+(y+.009)*Y,r1,teeth1,.013))
        second.append(gear(counter+(y-.009)*Y,counter+(y+.009)*Y,r2,teeth2,.013))
        if i%2 == 0:
            dogs.append(gear(main+(y-.027)*Y,main+(y-.017)*Y,.027,8,.014))
    add(41,"Eight forward ratios on primary shaft","metal",combine(first))
    add(41,"Constant-mesh secondary gear stack","titanium",combine(second))
    add(41,"Dog rings and longitudinal gearbox shafts","satin",combine(dogs+[
        cylinder(main-1.622*Y,main-1.265*Y,.014,72,bore=.0045),
        cylinder(counter-1.685*Y,counter-1.264*Y,.014,72,bore=.0045)]))
    top=gc+[0,.006,.148]
    rib=[]
    for y in np.linspace(-.141,.141,6):
        rib.append(tube([top+[-.080,y,-.001],top+[-.063,y,.005],top+[.056,y+.005,.005],
                          top+[.084,y+.011,-.002]],.0038,20,5))
    add(41,"Gear cover reinforcing ribs","satin",combine(rib))
    add(41,"Inspection cover perimeter fasteners","titanium",bolts([top+[s*.079,y,.001]
        for s in (-1,1) for y in np.linspace(-.158,.158,7)],Z,.0043,.0037))
    diff=centre("differential")
    body=[(-.133,.038),(-.116,.047),(-.092,.053),(-.079,.067),(-.058,.069),
          (-.038,.085),(.035,.085),(.061,.072),(.074,.065),(.084,.051),
          (.115,.049),(.127,.039),(.127,.023),(-.133,.023)]
    add(42,"Differential case and output journals","metal",lathe(diff,X,body,144))
    add(42,"Crown wheel and final drive pinion","titanium",combine([
        gear(diff-.061*X,diff-.044*X,.100,43,.049),
        gear(counter-1.668*Y,counter-1.646*Y,.039,14,.013)]))
    add(42,"Crown wheel retaining screws","satin",bolts([diff+[-.062,.075*np.cos(a),.075*np.sin(a)]
        for a in np.arange(12)*TAU/12],-X,.0053,.0043))
    for s,num in ((-1,43),(1,44)):
        w=ctx.d["wheels"]["rear"]
        outside=w["wheel_centre_x_abs_m"]-w["rim_overall_width_ref_m"]/2
        a=diff+s*.088*X
        b=np.array([s*(outside+.008),ctx.d["rear_axle_y_m"],w["wheel_centre_z_m"]])
        span=np.linalg.norm(b-a)
        ax=unit(b-a); label="Left" if s<0 else "Right"
        prof=[(0,.021),(.050,.021),(.061,.026),(.074,.024),(.099,.017),
              (span-.095,.017),(span-.071,.022),(span-.058,.024),(span-.04,.020),(span,.020),
              (span,.009),(0,.009)]
        add(num,label+" hollow halfshaft and transitions","titanium",lathe(a,ax,prof,96))
        boots=[]; rings=[];tri=[]
        for p,axis in ((a,ax),(b,-ax)):
            gland=[(0,.026),(.006,.036),(.016,.039)]
            for k in range(5):
                t=.018+k*.008
                peak=.0395-.0025*k
                gland.extend([(t,peak-.006),(t+.003,peak),(t+.006,peak-.001)])
            gland.extend([(.059,.022),(.064,.021),(.064,.015),(0,.018)])
            boots.append(lathe(p,axis,gland,128))
            rings.append(cylinder(p+.007*axis,p+.012*axis,.038,80,bore=.034,bevel=.0005))
            rings.append(cylinder(p+.059*axis,p+.063*axis,.023,72,bore=.020,bevel=.0004))
            tri.append(cylinder(p-.011*axis,p+.015*axis,.028,80,bore=.013))
        add(num,label+" CV bellows","rubber",combine(boots))
        add(num,label+" CV housings and clamps","metal",combine(rings+tri))
    valve=np.array([-.159,-1.407,.356])
    add(45,"Rear brake pressure and control manifold","metal",box(valve,[.064,.108,.057],.009))
    solenoids=[];pipes=[]
    for i,y in enumerate((-.032,0,.032)):
        p=valve+[.003,y,.025]
        solenoids.append(cylinder(p,p+.021*Z,.010,48,bore=.004))
        pipes.append(tube([p+.018*Z,p+[-.021,.005,.030],p+[-.046,-.012,.015],
                           [-.222,-1.486+i*.009,.351],[-.220,-1.578+i*.009,.340]],.0025,24,8))
    add(45,"Brake pressure solenoids","satin",combine(solenoids))
    add(45,"Rear brake hydraulic lines","titanium",combine(pipes))


def build(ctx):
    for tag in ("FL","FR","RL","RR"):
        corner(ctx,tag)
    package(ctx)
