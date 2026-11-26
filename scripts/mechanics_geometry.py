"""Array mesh primitives used by the MODE SWITCH mechanical assemblies."""

import itertools
import numpy as np


TAU = 2 * np.pi
UNIT = np.eye(3)
X, Y, Z = UNIT


def unit(a):
    a = np.asarray(a, dtype=float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.e-14)


def basis(axis):
    axis = unit(axis)
    u = unit(np.cross(UNIT[np.argmin(np.abs(axis))], axis))
    return axis, u, np.cross(axis, u)


def ring_surface(rings, closed=False):
    rows, sides, _ = rings.shape
    i = np.arange(rows if closed else rows - 1, dtype=np.int32)[:, None]
    j = np.arange(sides, dtype=np.int32)[None, :]
    a = i * sides
    b = ((i + 1) % rows) * sides
    k = (j + 1) % sides
    faces = np.stack((a+j, a+k, b+k, b+j), axis=-1).reshape(-1, 4)
    return np.asarray(rings.reshape(-1, 3), np.float32), faces


def lathe(centre, axis, profile, sides=96, modulation=None):
    axis, u, v = basis(axis)
    a = np.arange(sides) * TAU / sides
    radial = np.cos(a)[:, None]*u + np.sin(a)[:, None]*v
    profile = np.asarray(profile, dtype=float)
    offsets = profile[:, 0, None]
    radii = profile[:, 1, None]
    if modulation is not None:
        radii = radii * modulation(a, offsets)
    rings = np.asarray(centre) + offsets[:, :, None]*axis + radii[:, :, None]*radial
    return ring_surface(rings, True)


def cylinder(a, b, radius, sides=48, bore=None, bevel=None, modulation=None):
    a, b = np.asarray(a), np.asarray(b)
    length = np.linalg.norm(b-a)
    chamfer = min(radius*.14, length*.18) if bevel is None else bevel
    inner = max(radius*.055, .00012) if bore is None else bore
    return lathe(a, b-a, [(0, radius-chamfer), (chamfer, radius),
                          (length-chamfer, radius), (length, radius-chamfer),
                          (length, inner+chamfer*.3), (length-chamfer*.3, inner),
                          (chamfer*.3, inner), (0, inner+chamfer*.3)], sides, modulation)


def gear(a, b, rad, teeth, bore):
    def tooth(angle, offset):
        phase = (angle / TAU * teeth + offset / max(float(np.linalg.norm(np.subtract(b, a))), .001)*.18) % 1
        rise = np.minimum(np.clip((phase-.12)/.20, 0, 1), np.clip((.88-phase)/.20, 0, 1))
        return .86+.14*rise
    return cylinder(a, b, rad, teeth*12, bore, modulation=tooth)


def curve(points, per_segment=10):
    p = np.asarray(points, dtype=float)
    p = np.vstack((p[:1], p, p[-1:]))
    a, b, c, d = (p[i:len(p)-3+i] for i in range(4))
    t = np.linspace(0, 1, per_segment, endpoint=False)[None, :, None]
    layers = (.5 * (2*b[:, None] + (-a+c)[:, None]*t +
                    (2*a-5*b+4*c-d)[:, None]*t**2 +
                    (-a+3*b-3*c+d)[:, None]*t**3))
    return np.vstack((layers.reshape(-1, 3), p[-1:]))


def sweep(path, radius, sides=24, close_ends=False, radius2=None, reference=None, inner_fraction=.12):
    path = np.asarray(path, dtype=float)
    tangents = unit(np.gradient(path, axis=0))
    if reference is None:
        # Pick one reference that stays clear of every tangent along the route.
        choices = np.vstack((UNIT, unit([1,1,1]), unit([1,1,-1]), unit([-1,1,1])))
        reference = choices[np.argmin(np.max(np.abs(tangents@choices.T), axis=0))]
    u = unit(np.cross(reference, tangents))
    v = np.cross(tangents, u)
    a = np.arange(sides) * TAU / sides
    r1 = np.broadcast_to(radius, (len(path),))
    r2 = np.broadcast_to(radius if radius2 is None else radius2, (len(path),))
    rings = path[:, None] + (r1[:, None]*np.cos(a))[:, :, None]*u[:, None] + (r2[:, None]*np.sin(a))[:, :, None]*v[:, None]
    if close_ends:
        rings = np.concatenate((rings, path[::-1, None]+inner_fraction*(rings[::-1]-path[::-1, None])), axis=0)
    return ring_surface(rings, close_ends)


def tube(points, radius, sides=28, density=10, **kwargs):
    return sweep(curve(points, density), radius, sides, **kwargs)


def ellipsoid(centre, sizes, sides=32, rings=18):
    # Each pole is one vertex. Interior quads are triangulated for common arity.
    angles = np.arange(sides)*TAU/sides
    phi = np.linspace(-np.pi/2, np.pi/2, rings+2)[1:-1, None]
    unit_rings = np.stack((np.cos(phi)*np.cos(angles), np.cos(phi)*np.sin(angles),
                           np.sin(phi)*np.ones(sides)), -1)
    verts, q = ring_surface(np.asarray(centre) + unit_rings*np.asarray(sizes))
    verts = np.vstack((verts, np.asarray(centre)-sizes[2]*Z, np.asarray(centre)+sizes[2]*Z)).astype(np.float32)
    n = len(verts)-2
    j = np.arange(sides, dtype=np.int32)
    k = (j+1) % sides
    top = np.column_stack((j+n-sides,k+n-sides,np.full_like(j,n+1)))
    bottom = np.column_stack((k,j,np.full_like(j,n)))
    return verts, np.vstack((q[:,[0,1,2]],q[:,[0,2,3]],top,bottom))


def combine(pieces):
    if len(pieces) == 1:
        return pieces[0]
    arity = min(p[1].shape[1] for p in pieces)
    faces = []
    off = 0
    for vertices, polys in pieces:
        if arity == 3 and polys.shape[1] == 4:
            polys = np.concatenate((polys[:,[0,1,2]], polys[:,[0,2,3]]))
        faces.append(polys + off)
        off += len(vertices)
    return np.concatenate([p[0] for p in pieces]), np.concatenate(faces)


def rounded_box(p, centre, half, radius):
    d = np.abs(p - centre) - (np.asarray(half) - radius)
    return np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(np.max(d, axis=-1), 0) - radius


def capsule(p, a, b, radius):
    ab = np.subtract(b, a)
    pa = p-a
    t = np.clip(np.sum(pa*ab, axis=-1)/np.dot(ab,ab), 0, 1)
    return np.linalg.norm(pa-t[:,None]*ab, axis=-1)-radius


def soft_union(a, b, radius):
    h = np.maximum(radius-np.abs(a-b), 0)/radius
    return np.minimum(a, b) - h*h*radius*.25


def surface_nets(field, lo, hi, spacing):
    """One dual vertex per cut cell. Newton projection follows centroid fitting."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    shape = np.ceil((hi-lo)/spacing).astype(int)+1
    step = (hi-lo)/(shape-1)
    axes = [np.linspace(a,b,n, dtype=np.float32) for a,b,n in zip(lo,hi,shape)]
    pos = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1,3)
    values = np.empty(len(pos), dtype=np.float32)
    for start in range(0, len(pos), 80000):
        values[start:start+80000] = field(pos[start:start+80000])
    values = values.reshape(shape)
    offsets = np.array(list(itertools.product((0,1), repeat=3)))
    at_corners = [values[tuple(slice(k,k+n-1) for k,n in zip(o,shape))] for o in offsets]
    below = at_corners[0] < 0
    cut = np.zeros_like(below)
    for corner in at_corners[1:]:
        cut |= (corner < 0) != below
    ijk = np.column_stack(np.nonzero(cut))
    indices = tuple(ijk.T)
    signed = np.stack([view[indices] for view in at_corners], axis=-1)
    total = np.zeros((len(ijk),3))
    count = np.zeros(len(ijk))
    for i,j in itertools.combinations(range(8), 2):
        delta = offsets[j]-offsets[i]
        if np.count_nonzero(delta) != 1:
            continue
        selected = (signed[:,i]<0) != (signed[:,j]<0)
        f, g = signed[selected,i], signed[selected,j]
        total[selected] += offsets[i]+(f/(f-g))[:,None]*delta
        count[selected] += 1
    cell = lo+ijk*step
    vertices = cell+(total/count[:,None])*step
    for _ in range(2):
        h = step*.035
        grad = np.stack([(field(vertices+e*h)-field(vertices-e*h))/(2*h[i])
                         for i,e in enumerate(UNIT)], axis=-1)
        newton = (field(vertices)/np.maximum(np.sum(grad**2, axis=-1),1.e-9))[:,None]*grad
        vertices = np.clip(vertices-newton, cell+.002*step, cell+.998*step)
    lookup = np.full(cut.shape, -1, np.int32)
    lookup[indices] = np.arange(len(ijk),dtype=np.int32)
    faces = []
    for axis in range(3):
        v, w = (axis+1)%3, (axis+2)%3
        low = [slice(1,-1)]*3
        high = low.copy()
        low[axis], high[axis] = slice(None,-1), slice(1,None)
        f,g = values[tuple(low)],values[tuple(high)]
        cross = (f<0)!=(g<0)
        edge = np.column_stack(np.nonzero(cross))
        edge[:,[v,w]] += 1
        cells = []
        for dv,dw in ((-1,-1),(0,-1),(0,0),(-1,0)):
            c = edge.copy()
            c[:,v] += dv
            c[:,w] += dw
            cells.append(lookup[tuple(c.T)])
        quads = np.stack(cells,axis=-1)
        if np.any(quads<0):
            raise ValueError("Surface-net connectivity extends beyond sampled volume")
        reverse = f[cross] >= 0
        quads[reverse] = quads[reverse,::-1]
        faces.append(quads)
    return vertices.astype(np.float32), np.concatenate(faces)


def box(centre, size, bevel=.008, resolution=32):
    size = np.asarray(size, dtype=float)
    half = size/2
    bevel = min(bevel, min(half)*.75)
    spacer = max(min(size)/10, max(size)/resolution)
    lo = -half-1.7*spacer
    hi = -lo
    verts, faces = surface_nets(lambda p: rounded_box(p, 0, half, bevel), lo, hi, spacer)
    return verts+np.asarray(centre, np.float32), faces
