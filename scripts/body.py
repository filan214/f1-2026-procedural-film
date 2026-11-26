"""Parametric exterior and cockpit for the MODE SWITCH chassis, in car-space metres."""

import numpy as np


def _pchip(knots, values, t):
    """Shape-preserving cubic Hermite sections, including nonuniform station spacing."""
    knots, values, t = np.asarray(knots), np.asarray(values, dtype=float), np.asarray(t)
    h = np.diff(knots)
    delta = np.diff(values, axis=0) / h[:, None]
    slopes = np.empty_like(values)
    slopes[0], slopes[-1] = delta[0], delta[-1]
    a, b = delta[:-1], delta[1:]
    w1, w2 = (2*h[1:]+h[:-1])[:, None], (h[1:]+2*h[:-1])[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        slopes[1:-1] = np.where(a*b > 0, (w1+w2)/(w1/a+w2/b), 0)
    i = np.clip(np.searchsorted(knots, t, side="right")-1, 0, len(knots)-2)
    u = ((t-knots[i])/h[i])[:, None]
    return ((1+2*u)*(1-u)**2*values[i] + u*(1-u)**2*h[i,None]*slopes[i]
            + u*u*(3-2*u)*values[i+1] + u*u*(u-1)*h[i,None]*slopes[i+1])


def _curve(points, n=80, closed=False):
    points = np.asarray(points, dtype=float)
    if closed:
        ext = np.concatenate((points[-1:], points, points[:2]))
        t = np.linspace(1, len(points)+1, n, endpoint=False)
    else:
        ext = np.concatenate((points[:1], points, points[-1:]))
        t = np.linspace(1, len(points), n)
    i = np.minimum(t.astype(int), len(ext)-3)
    u = (t-i)[:,None]
    a, b, c, d = ext[i-1], ext[i], ext[i+1], ext[i+2]
    return 0.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u**3)


def _grid(n, m, wrap):
    i, j = np.meshgrid(np.arange(n-1, dtype=np.int32),
                       np.arange(m if wrap else m-1, dtype=np.int32), indexing="ij")
    a, b = i*m+j, i*m+(j+1)%m
    return np.stack((a,b,b+m,a+m),-1).reshape(-1,4)


def _skin(ctx, name, pid, rings, material="carbon", rig="chassis", caps=True, inward=False):
    rings = np.asarray(rings, dtype=np.float32)
    n, m = rings.shape[:2]
    if m%2:
        raise ValueError("Even cross-section sample count required")
    verts, faces = rings.reshape(-1,3), _grid(n,m,True)
    # Determine the orientation at several sections, including a mirrored left-hand loft.
    i = np.arange(0,n-1,max(1,(n-1)//9))
    normals = np.cross(np.roll(rings[i],-1,axis=1)-rings[i], rings[i+1]-rings[i])
    flip = np.sum(normals*(rings[i]-rings[i].mean(axis=1,keepdims=True))) < 0
    if caps:
        ringcentres = rings[[0,-1]].mean(axis=1)
        first, last = len(verts), len(verts)+1
        j = np.arange(0,m,2,dtype=np.int32)
        cap0 = np.stack((np.full_like(j,first),(j+2)%m,j+1,j),-1)
        cap1 = np.stack((np.full_like(j,last),(n-1)*m+j,(n-1)*m+j+1,(n-1)*m+(j+2)%m),-1)
        verts = np.vstack((verts,ringcentres))
        faces = np.concatenate((faces,cap0,cap1))
    if bool(flip) != bool(inward):
        faces = faces[:,::-1]
    return ctx.mesh(name,pid,np.ascontiguousarray(verts),np.ascontiguousarray(faces),material,rig=rig)


def _sheet(ctx,name,pid,points,material,rig="chassis",reverse=False):
    points = np.asarray(points,dtype=np.float32)
    faces = _grid(*points.shape[:2],False)
    if reverse:
        faces = faces[:,::-1]
    return ctx.mesh(name,pid,points.reshape(-1,3),np.ascontiguousarray(faces),material,rig=rig)


def _spow(a,p):
    return np.sign(a)*np.abs(a)**p


def _station_rings(rows,n=160,m=112):
    """Y stations with centre X, half-width, lower/upper Z, oval exponent, and lean."""
    rows=np.asarray(rows,dtype=float)
    rows=rows[np.argsort(rows[:,0])]
    y=np.linspace(rows[0,0],rows[-1,0],n)
    x,w,bot,top,p,lean=_pchip(rows[:,0],rows[:,1:],y).T[:,:,None]
    th=np.linspace(0,2*np.pi,m,endpoint=False)
    h=_spow(np.sin(th),p)
    xx=x+w*_spow(np.cos(th),p)+lean*h
    zz=(top+bot)/2+(top-bot)/2*h
    return np.stack((xx,np.broadcast_to(y[:,None],xx.shape),zz),-1)


def _tube(ctx,name,pid,points,radius,material,rig="chassis",samples=48,sides=16,closed=False):
    raw=np.asarray(points,dtype=float)
    path=_curve(raw,samples,closed)
    tangent=(np.roll(path,-1,axis=0)-np.roll(path,1,axis=0)) if closed else np.gradient(path,axis=0)
    tangent/=np.maximum(1e-12,np.linalg.norm(tangent,axis=1))[:,None]
    # One reference perpendicular to the dominant direction keeps sections from rolling.
    axis=np.eye(3)[np.argmin(np.max(np.abs(tangent),axis=0))]
    u=np.cross(tangent,axis)
    u/=np.maximum(1e-12,np.linalg.norm(u,axis=1))[:,None]
    v=np.cross(tangent,u)
    t=np.linspace(0,2*np.pi,sides,endpoint=False)
    if np.isscalar(radius):
        r=np.full(len(path),radius)
    else:
        r=_pchip(np.linspace(0,1,len(radius)),np.array(radius)[:,None],np.linspace(0,1,len(path)))[:,0]
    coords=path[:,None,:]+r[:,None,None]*(np.cos(t)[None,:,None]*u[:,None,:]+np.sin(t)[None,:,None]*v[:,None,:])
    if closed:
        coords=np.concatenate((coords,coords[:1]))
    return _skin(ctx,name,pid,coords,material,rig,caps=not closed)


def _oval(ctx,name,pid,centre,radii,mat,rig="chassis",n=44,m=64):
    lat=np.linspace(-np.pi/2+.012,np.pi/2-.012,n)[:,None]
    t=np.linspace(0,2*np.pi,m,endpoint=False)
    x=np.cos(lat)*np.cos(t)
    rings=np.stack((x,np.cos(lat)*np.sin(t),np.broadcast_to(np.sin(lat),x.shape)),-1)
    return _skin(ctx,name,pid,np.array(centre)+rings*np.array(radii),mat,rig)


def _plate(ctx,name,pid,contour,extrude,material,rig="chassis",samples=56):
    edge=_curve(contour,samples,closed=True)
    offset=np.asarray(extrude,dtype=float)
    rings=np.stack((edge-offset/2,edge-offset*.35,edge+offset*.35,edge+offset/2))
    return _skin(ctx,name,pid,rings,material,rig)


def _section(ctx,name,pid,rows,mat="carbon",n=180,m=112,caps=True):
    return _skin(ctx,name,pid,_station_rings(rows,n,m),mat,caps=caps)


def _floor(ctx):
    # Flat central floor, stepped shoulders and a swept diffuser exit share a crowned top.
    y=np.linspace(-2.0,1.25,236)
    u=np.linspace(-1,1,164)
    ref=[[-2.00,.36,.214],[-1.88,.395,.162],[-1.54,.46,.083],[-1.32,.524,.068],
         [-1.18,.65,.063],[-.83,.68,.057],[-.27,.718,.055],[.31,.737,.058],
         [.48,.735,.069],[.59,.845,.077],[.75,.817,.079],[.93,.364,.083],[1.25,.081,.119]]
    a=np.asarray(ref)
    w,z=_pchip(a[:,0],a[:,1:],y).T
    xx=w[:,None]*u
    zz=z[:,None]+.016*np.abs(u)**3
    yy=np.broadcast_to(y[:,None],xx.shape)
    top=np.stack((xx,yy,zz),-1)
    bot=top[:,::-1].copy()
    bot[:,:,2]-=.021
    _skin(ctx,"Floor | pressure surface and stepped shoulders","B01",np.concatenate((top,bot),axis=1),"carbon")
    _section(ctx,"Plank | replaceable wear strip","B03",
             [[-1.71,0,.087,.059,.070,.28,0],[-1.05,0,.145,.051,.062,.18,0],
              [.39,0,.145,.036,.048,.18,0],[1.02,0,.047,.033,.046,.4,0]],"dark",78,32)
    for side in (-1,1):
        for i,x in enumerate((.095,.205,.333)):
            outline=[(side*x,-1.23,.064),(side*(x+.012),-1.50,.089),
                     (side*(x+.021),-1.98,.219),(side*(x+.022),-2.015,.20),
                     (side*(x+.006),-1.986,.085),(side*x,-1.55,.055)]
            _plate(ctx,f"Diffuser | guide {side:+d} {i+1}","B02",outline,(.006,0,0),"carbon_edge")
        pts=[(side*.40,-1.70,.105),(side*.54,-1.29,.083),(side*.67,-1.09,.080),
             (side*.714,-.19,.075),(side*.74,.37,.077),(side*.82,.58,.106)]
        _tube(ctx,f"Floor | rolled outer edge {side:+d}","B01",pts,[.010,.013,.012,.009,.009,.005],
              "carbon_edge",samples=132)
        for i in range(3):
            x=.535+.068*i
            outline=[(side*x,.22,.084),(side*(x+.012),.49,.22+.033*i),
                     (side*(x+.028),.77,.24+.033*i),(side*(x+.033),.84,.16),
                     (side*(x+.018),.71,.086)]
            _plate(ctx,f"Floor | inlet strake {side:+d} {i+1}","B01",outline,(.006,0,0),"carbon",samples=40)


def _nose_and_tub(ctx):
    _section(ctx,"Nose | tapered impact fairing","B04",
             [[.55,0,.262,.214,.639,.66,0],[.73,0,.245,.225,.634,.69,0],
              [1.06,0,.217,.246,.574,.69,0],[1.45,0,.170,.255,.502,.70,0],
              [1.81,0,.143,.249,.441,.74,0],[2.16,0,.121,.220,.355,.73,0],
              [2.46,0,.106,.183,.286,.76,0],[2.72,0,.097,.161,.232,.80,0],
              [2.85,0,.075,.154,.213,.85,0],[2.893,0,.025,.165,.193,1,0]],"satin",240,144)
    _section(ctx,"Survival cell | forward footbox","B05",
             [[.53,0,.26,.17,.615,.53,0],[.80,0,.229,.177,.60,.58,0],
              [1.21,0,.19,.204,.51,.61,0],[1.55,0,.138,.239,.425,.72,0]],"carbon",124,100)
    _section(ctx,"Survival cell | seat floor","B05",
             [[-.51,0,.208,.142,.279,.48,0],[-.31,0,.25,.131,.281,.40,0],
              [.34,0,.241,.142,.268,.45,0],[.66,0,.217,.159,.287,.48,0]],"carbon",112,72)
    _section(ctx,"Survival cell | aft bulkhead","B05",
             [[-.59,0,.216,.145,.641,.62,0],[-.41,0,.281,.15,.714,.60,0],
              [-.30,0,.284,.171,.692,.62,0],[-.238,0,.222,.19,.638,.65,0]],"carbon",72,96)
    for s in (-1,1):
        rows=[[y,s*x,w,bot,top,p,s*lean] for y,x,w,bot,top,p,lean in
              [[-.40,.241,.064,.19,.68,.58,.022],[-.25,.243,.064,.18,.699,.51,.023],
               [-.02,.238,.058,.167,.673,.48,.029],[.24,.228,.065,.165,.609,.50,.023],
               [.45,.193,.080,.172,.581,.54,.017],[.58,.150,.111,.179,.62,.59,.007],
               [.67,.121,.116,.184,.622,.66,.003]]]
        _section(ctx,f"Survival cell | cockpit sill {s:+d}","B05",rows,"carbon",126,80)
        _tube(ctx,f"Cockpit | exposed rim welt {s:+d}","B05",
              [(s*.234,-.35,.676),(s*.274,-.20,.699),(s*.268,.008,.671),
               (s*.24,.235,.617),(s*.204,.392,.590),(s*.142,.51,.594),(0,.565,.609)],
              [.012,.013,.010,.009,.010,.013,.013],"carbon_edge",samples=118,sides=20)
        _tube(ctx,f"Nose | access-panel seam {s:+d}","B04",
              [(s*.183,.69,.601),(s*.161,1.02,.548),(s*.133,1.43,.48),
               (s*.102,1.83,.412),(s*.076,2.17,.336)],[.0015]*5,"carbon_edge",samples=96,sides=8)
        for i,(y,z,x) in enumerate(((.77,.601,.177),(1.19,.516,.15),(1.68,.444,.119),(2.30,.31,.084))):
            _oval(ctx,f"Nose | flush fastener {s:+d} {i+1}","B04",(s*x,y,z),(.0045,.0045,.0015),
                  "titanium",n=8,m=12)


def _sidepods(ctx):
    for s in (-1,1):
        pid="B06" if s<0 else "B07"
        data=[[-1.47,.251,.055,.296,.382,.70,0],[-1.27,.272,.102,.265,.412,.61,.008],
              [-1.03,.317,.157,.221,.444,.60,.020],[-.72,.372,.188,.197,.487,.56,.043],
              [-.40,.426,.203,.218,.552,.56,.052],[-.12,.446,.207,.262,.588,.51,.057],
              [.16,.447,.199,.347,.602,.48,.036],[.30,.444,.193,.396,.611,.48,.012],
              [.37,.444,.186,.423,.613,.50,.006]]
        rows=[[y,s*x,w,bo,hi,p,s*lean] for y,x,w,bo,hi,p,lean in data]
        rings=_station_rings(rows,212,140)
        # Sides sweep back from the high inner inlet corner towards the outer edge.
        rings[:,:,1]-=.061*np.abs((rings[:,:,0]-s*.44)/.22)*np.clip((rings[:,:,1]+.13)/.5,0,1)
        _skin(ctx,f"Sidepod | swept undercut skin {s:+d}",pid,rings,"satin",caps=False)
        front=rings[-1]
        c=front.mean(axis=0)
        inner=(front-c)*np.array([.90,1,.71])+c
        inner[:,1]+=.014
        mid=(inner+front)/2
        mid[:,1]+=.011
        _skin(ctx,f"Sidepod | rounded intake lip {s:+d}",pid,np.stack((front,mid,inner)),"carbon_edge",caps=False)
        deep=c+(inner-c)*np.array([.82,.85,.68])+np.array([s*.002,-.15,-.016])
        _skin(ctx,f"Sidepod | dark intake duct {s:+d}",pid,np.stack((inner,deep)),"carbon",caps=False,inward=True)
        throat=c+(deep-c)*np.array([.83,1,.7])+np.array([0,-.019,0])
        _skin(ctx,f"Sidepod | radiator throat shadow {s:+d}",pid,np.stack((deep,throat)),"dark")
        aft=rings[0]
        ac=aft.mean(axis=0)
        lip=ac+(aft-ac)*.80
        lip[:,1]-=.008
        _skin(ctx,f"Sidepod | outlet rolled lip {s:+d}",pid,np.stack((aft,lip)),"carbon_edge",caps=False)
        well=ac+(lip-ac)*.78+np.array([0,.065,.01])
        _skin(ctx,f"Sidepod | recessed outlet {s:+d}",pid,np.stack((lip,well)),"dark",caps=False,inward=True)
        # Shallow hot-air louvres follow the falling upper shoulder, outside the inlet cavity.
        for i in range(7):
            y=-.17-i*.075
            station=rings[np.argmin(np.abs(rings[:,:,1].mean(axis=1)-y))]
            near=station[(s*station[:,0]>.35)&(station[:,2]>.37)]
            def surf(x):
                half=near[near[:,2]>np.median(near[:,2])]
                return float(half[np.argmin(np.abs(s*half[:,0]-x)),2])
            xi,xo=.376+.003*i,.525+.003*i
            a,b=surf(xi),surf(xo)
            edge=[(s*xi,y+.015,a+.003),(s*(xi+.02),y+.020,a+.005),
                  (s*xo,y-.024,b+.005),(s*(xo+.012),y-.043,b+.002),
                  (s*(xi+.008),y-.002,a+.003)]
            _plate(ctx,f"Sidepod | louvre aperture {s:+d} {i+1}",pid,edge,(0,0,.002),"dark",samples=40)
            _tube(ctx,f"Sidepod | louvre blade {s:+d} {i+1}",pid,edge[:3],[.0015,.0035,.0015],
                  "carbon_edge",samples=28,sides=8)


def _deck(ctx):
    _section(ctx,"Engine cover | tapered dorsal cowl","B08",
             [[-1.674,0,.092,.207,.582,.74,0],[-1.53,0,.115,.226,.632,.74,0],
              [-1.29,0,.152,.241,.710,.83,0],[-1.01,0,.187,.262,.801,.90,0],
              [-.77,0,.211,.283,.869,.93,0],[-.57,0,.215,.302,.923,.94,0],
              [-.38,0,.205,.324,.933,.96,0],[-.32,0,.173,.352,.879,.92,0]],"satin",228,144)
    fin=[(0,-.37,.916),(0,-.421,1.002),(0,-.556,.995),(0,-.864,.938),(0,-1.189,.870),
         (0,-1.461,.813),(0,-1.558,.765),(0,-1.624,.604),(0,-1.477,.620),
         (0,-1.180,.703),(0,-.848,.807),(0,-.541,.898)]
    _plate(ctx,"Engine cover | tapering dorsal fin","B08",fin,(.012,0,0),"carbon",samples=160)
    # Rounded triangular roll-hoop intake. The duct interior and rounded lip have actual depth.
    ctr=np.array([0,-.306,.913])
    outline=np.array([[0,0,.118],[.072,0,.084],[.127,0,.006],[.121,0,-.045],
                      [.070,0,-.063],[-.070,0,-.063],[-.121,0,-.045],[-.127,0,.006],[-.072,0,.084]])
    lip=_curve(outline,120,True)+ctr
    lip[:,1]-=.040*(lip[:,2]-.85)/.18
    rear=ctr+(lip-ctr)*[.93,1,.88]+[0,-.265,-.031]
    _skin(ctx,"Airbox | inlet and roll-hoop housing","B09",np.stack((lip,rear)),"carbon",caps=False)
    ins=ctr+(lip-ctr)*[.79,1,.70]+[0,.006,.003]
    arc=(lip+ins)*.5
    arc[:,1]+=.009
    _skin(ctx,"Airbox | return radius","B09",np.stack((lip,arc,ins)),"satin",caps=False)
    deep=ctr+(ins-ctr)*[.71,1,.70]+[0,-.155,-.015]
    _skin(ctx,"Airbox | inner wall and plenum shadow","B09",np.stack((ins,deep)),"dark",caps=False,inward=True)
    _skin(ctx,"Airbox | recessed intake throat","B09",np.stack((deep,deep+[0,-.012,0])),"dark")
    _tube(ctx,"Airbox | intake splitter","B09",[(0,-.324,.859),(0,-.344,.917),(0,-.346,.987)],
          [.005,.006,.003],"carbon_edge",samples=44)
    for s in (-1,1):
        _tube(ctx,f"Engine cover | service seam {s:+d}","B08",
              [(s*.163,-.352,.786),(s*.157,-.588,.80),(s*.146,-.96,.687),
               (s*.111,-1.295,.589),(s*.080,-1.562,.528)],.0017,"carbon_edge",samples=98,sides=8)
    _section(ctx,"Tail | rear impact structure and rain-light carrier","B45",
             [[-2.247,0,.052,.311,.45,.35,0],[-2.19,0,.064,.285,.458,.45,0],
              [-1.87,0,.105,.242,.477,.56,0],[-1.68,0,.132,.200,.505,.66,0]],"carbon",102,80)
    _section(ctx,"Tail | rain-light optical window","B45",
             [[-2.255,0,.039,.327,.436,.26,0],[-2.247,0,.044,.324,.439,.25,0]],"dark",3,48)
    for i in range(3):
        for j in range(5):
            _oval(ctx,f"Rain light | optical element {j+1}.{i+1}","B45",
                  ((i-1)*.019,-2.256,.337+j*.020),(.0056,.002,.0063),"lens",n=9,m=12)


def _cockpit(ctx):
    # Seatback, head restraint, pilot and wheel occupy the open cavity between the two load-bearing sills.
    _section(ctx,"Cockpit | moulded seat insert","B30",
             [[-.247,0,.168,.28,.65,.56,0],[-.148,0,.159,.258,.57,.61,0],
              [.008,0,.157,.246,.419,.66,0],[.280,0,.13,.242,.318,.65,0]],"foam",90,76)
    for s in (-1,1):
        rows=[[-.304,s*.182,.064,.593,.72,.52,0],[-.198,s*.202,.052,.617,.718,.52,0],
              [-.033,s*.208,.043,.611,.684,.51,0],[.132,s*.198,.034,.584,.635,.55,0]]
        _section(ctx,f"Headrest | removable energy foam {s:+d}","B25",rows,"foam",76,60)
    _section(ctx,"Headrest | rear cushion","B25",
             [[-.315,0,.173,.595,.704,.45,0],[-.246,0,.172,.604,.698,.47,0]],"foam",28,60)
    _section(ctx,"Driver | suited torso and shoulders","B28",
             [[-.200,0,.142,.34,.575,.85,0],[-.119,0,.2,.369,.641,.78,0],
              [-.042,0,.191,.398,.653,.83,0],[.084,0,.166,.363,.548,.90,0],
              [.177,0,.125,.305,.442,.91,0]],"cloth",92,86)
    head=np.array(ctx.d["cockpit"]["driver_helmet_centre_xyz_m"])
    # Cross sections progress from a square jaw to a domed crown. Face points forward.
    zdata=np.array([[-.126,.060,.076,.015],[-.110,.095,.104,.024],[-.080,.116,.131,.022],
                    [-.032,.130,.144,.012],[.017,.135,.143,.001],[.054,.129,.134,-.004],
                    [.098,.102,.103,-.007],[.123,.062,.063,-.008],[.136,.012,.014,-.008]])
    zz=np.linspace(zdata[0,0],zdata[-1,0],101)
    ww,hh,cy=_pchip(zdata[:,0],zdata[:,1:],zz).T[:,:,None]
    ang=np.linspace(0,2*np.pi,144,endpoint=False)
    xx=ww*_spow(np.sin(ang),.89)
    yy=cy+hh*_spow(np.cos(ang),.91)
    _skin(ctx,"Helmet | chinbar and crown","B29",head+np.stack((xx,yy,np.broadcast_to(zz[:,None],xx.shape)),-1),"helmet")
    theta=np.linspace(-1.43,1.43,112)
    u=np.linspace(0,1,25)[:,None]
    low=-.041+.024*(np.abs(theta)/1.43)**1.6
    high=.044+.009*np.cos(theta)
    visor_z=low+u*(high-low)
    visor_w,visor_h,visor_c = _pchip(zdata[:,0],zdata[:,1:],visor_z.flatten()).T.reshape(3,*visor_z.shape)
    vx=(visor_w+.0027)*_spow(np.sin(theta),.89)
    vy=visor_c+(visor_h+.003)*_spow(np.cos(theta),.91)
    visor=head+np.stack((vx,vy,visor_z),-1)
    _sheet(ctx,"Helmet | wraparound visor","B29",visor,"visor",reverse=True)
    for j,edge in enumerate((visor[0],visor[-1])):
        _tube(ctx,f"Helmet | visor seal {j+1}","B29",edge[::8],.0021,"rubber",samples=76,sides=10)
    for s in (-1,1):
        _oval(ctx,f"Helmet | visor pivot {s:+d}","B29",head+[s*.136,.018,.005],(.0023,.013,.012),
              "titanium",n=18,m=28)
        _tube(ctx,f"Driver | forearm and elbow {s:+d}","B28",
              [(s*.16,-.036,.60),(s*.195,.077,.520),(s*.182,.184,.485),
               (s*.148,.289,.534),(s*.126,.364,.562)],[.046,.046,.040,.031,.034],
              "cloth",samples=65,sides=44)
        _oval(ctx,f"Driver | gloved hand {s:+d}","B28",(s*.123,.37,.566),(.043,.034,.050),
              "cloth",n=38,m=44)
        for k in range(2):
            _tube(ctx,f"Driver | shoulder harness stitching {s:+d} {k+1}","B28",
                  [(s*(.11+.013*k),-.05,.638),(s*(.091+.013*k),.015,.6),
                   (s*(.064+.013*k),.111,.506)],.004,"dark",samples=29,sides=8)
    wheel=ctx.d["cockpit"]["steering_wheel_centre_xyz_m"]
    x,y,z=wheel
    contour=[(-.138,y,.040),(-.106,y,.079),(-.063,y,.084),(0,y,.073),
             (.065,y,.084),(.115,y,.074),(.14,y,.041),(.140,y,-.023),(.105,y,-.068),
             (.051,y,-.068),(0,y,-.048),(-.060,y,-.07),(-.119,y,-.063),(-.14,y,-.03)]
    _plate(ctx,"Steering wheel | carbon control face","B26",[(x+u,v,z+w) for u,v,w in contour],
           (0,.031,0),"carbon",samples=96)
    screen=[(-.065,y-.018,z+.056),(.062,y-.018,z+.056),(.059,y-.018,z-.007),(-.062,y-.018,z-.007)]
    _plate(ctx,"Steering wheel | recessed instrument display","B26",screen,(0,.002,0),"visor",samples=28)
    for s in (-1,1):
        _tube(ctx,f"Steering wheel | palm grip {s:+d}","B26",
              [(s*.106,y,.644),(s*.13,y,.62),(s*.129,y,.57),(s*.106,y,.528)],
              [.015,.021,.022,.013],"rubber",samples=48,sides=28)
        _tube(ctx,f"Steering wheel | shift paddle {s:+d}","B26",
              [(s*.066,y+.028,.553),(s*.103,y+.026,.565),(s*.125,y+.023,.597)],
              [.012,.011,.005],"carbon_edge",samples=36)
    for i in range(5):
        _oval(ctx,f"Steering wheel | shift lamp {i+1}","B26",((i-2)*.017,y-.018,z+.065),
              (.0038,.0017,.0024),"lens",n=8,m=12)
    _tube(ctx,"Steering column | splined column","B27",[(0,.398,.563),(0,.551,.475),(0,.731,.401)],
          [.019,.015,.017],"titanium",samples=50,sides=24)
    _tube(ctx,"Steering rack | transverse housing","B27",[(-.181,1.537,.383),(0,1.537,.383),(.181,1.537,.383)],
          [.017,.022,.017],"metal",samples=25,sides=20)


def _halo_and_mirrors(ctx):
    h=ctx.d["halo"]
    foot=np.array(h["front_foot_xyz_m"])
    crown=np.array(h["front_crown_xyz_m"])
    _tube(ctx,"Halo | faired centre leg","B24",
          [foot,foot+[0,-.026,.068],crown+[0,.065,-.054],crown],
          [.034,.023,.024,.034],"titanium",samples=94,sides=48)
    for s in (-1,1):
        rear=h["rear_feet_xyz_m"][0 if s==-1 else 1]
        _tube(ctx,f"Halo | forged upper rail {s:+d}","B24",
              [crown,(s*.096,.338,.945),(s*.210,.249,.934),(s*.261,.088,.902),
               (s*.280,-.092,.845),(s*.291,-.227,.759),rear],
              [.033,.027,.024,.025,.026,.030,.049],"titanium",samples=132,sides=48)
        _section(ctx,f"Halo | blended rear foot {s:+d}","B24",
                 [[-.351,s*.271,.041,.663,.694,.54,0],[-.294,s*.279,.047,.659,.746,.58,0],
                  [-.227,s*.277,.031,.666,.745,.68,0],[-.177,s*.271,.019,.67,.695,.81,0]],
                 "titanium",48,42)
        # Mirror shells are tiny oval aerofoils with a recessed rear-facing glass.
        _tube(ctx,f"Mirror | blade stay {s:+d}","B05",
              [(s*.214,.475,.553),(s*.282,.458,.565),(s*.386,.474,.614),(s*.482,.487,.626)],
              [.010,.009,.008,.012],"carbon",samples=54,sides=18)
        _section(ctx,f"Mirror | cowl {s:+d}","B05",
                 [[.444,s*.506,.083,.609,.648,.53,0],[.473,s*.506,.088,.609,.654,.50,0],
                  [.501,s*.506,.070,.610,.648,.65,0],[.53,s*.505,.024,.623,.639,.78,0]],
                 "satin",46,54)
        _oval(ctx,f"Mirror | glass {s:+d}","B05",(s*.506,.442,.629),(.072,.0019,.0135),
              "visor",n=22,m=40)
    _section(ctx,"Halo | flared forward foot","B24",
             [[.549,0,.036,.593,.632,.52,0],[.603,0,.045,.591,.663,.52,0],
              [.637,0,.036,.591,.639,.63,0],[.674,0,.010,.595,.605,.73,0]],"titanium",44,48)


def _foil(ctx,name,pid,span,leading,chord,height,incidence,thickness,rig="chassis",n=116,m=128):
    """Cosine-spaced chord samples retain the nose radius and the carbon trailing edge."""
    x=np.linspace(*span,n)
    # The lower and upper contour meet at the radiused leading edge and finite trailing lip.
    a=np.linspace(0,2*np.pi,m,endpoint=False)
    u=(1-np.cos(a))/2
    v=np.sign(np.sin(a))
    camber=-.031*4*u*(1-u)
    thickness_dist=5*(.2969*np.sqrt(u)-.126*u-.3516*u*u+.2843*u**3-.1015*u**4)
    le,cc,z,inc=(np.broadcast_to(f(x),x.shape)[:,None] for f in (leading,chord,height,incidence))
    profiles=cc*(camber+thickness*thickness_dist*v)
    # Upwards trailing edges give downforce incidence on this +Y-forward model.
    yy=le-cc*u*np.cos(inc)+profiles*np.sin(inc)
    zz=z+cc*u*np.sin(inc)+profiles*np.cos(inc)
    rings=np.stack((np.broadcast_to(x[:,None],yy.shape),yy,zz),-1)
    _skin(ctx,name,pid,rings,"carbon",rig)
    e=m//2
    # The ply face is integrated into the foil edge and inherits precisely the same hinge.
    edge=rings[:,e-1:e+2].copy()
    edge[:,:,1]-=.00025
    _sheet(ctx,name+" | exposed trailing ply",pid,edge,"carbon_edge",rig)


def _wings(ctx):
    wf,wr=ctx.d["wings"]["front"],ctx.d["wings"]["rear"]
    ci,co=wf["active_inner_x_abs_m"],wf["active_outer_x_abs_m"]
    hf=2.641
    zf=.174
    hinges={"flap_fl":(-.365,hf,zf),"flap_fr":(.365,hf,zf),
            "flap_rear":(0,wr["hinge_y_m"],wr["hinge_z_m"])}
    if hasattr(ctx,"hinges"):
        ctx.hinges.update(hinges)
    else:
        ctx.hinges=hinges
    half=wf["profile_span_m"]/2
    def tspan(x): return np.abs(x)/half
    def main_le(x): return wf["centreline_leading_y_m"]-.221*tspan(x)**1.4
    def main_te(x): return hf-.012+.018*(1-tspan(x))**2
    def front_base(x): return .122+.039*tspan(x)**1.55
    def fixed_front(x): return np.radians(7.5+2.4*tspan(x))
    _foil(ctx,"Front wing | fixed gull mainplane","B10",(-half,half),main_le,
          lambda x:(main_le(x)-main_te(x))/np.cos(fixed_front(x)),front_base,fixed_front,.097,n=274,m=168)
    # Straight-state inner flaps sit just behind and above the mainplane. Short fixed
    # shoulders on both sides of the hinges preserve the section through each spanwise cut.
    for j in range(2):
        def first_le(x): return hf+.010-.012*tspan(x)**2
        def first_ch(x): return .131-.013*tspan(x)
        def second_le(x): return first_le(x)-first_ch(x)+.011
        def second_ch(x): return .100-.014*tspan(x)
        lead=first_le if j==0 else second_le
        chord=first_ch if j==0 else second_ch
        def base(x):
            if j==0:
                return zf+.006*np.cos(np.pi*tspan(x))
            return zf+.030+.003*np.cos(np.pi*tspan(x))
        for s,rig in ((-1,"flap_fl"),(1,"flap_fr")):
            for left,right,active,label in ((.003,ci-.001,False,"centre"),
                                            (ci+.001,co-.001,True,"movable span"),
                                            (co+.001,half,False,"endplate shoulder")):
                span=sorted((s*left,s*right))
                _foil(ctx,f"Front wing | {'primary' if j==0 else 'secondary'} {label} {s:+d}",
                      ("B11" if j==0 else "B12") if active else "B10",span,lead,chord,base,
                      lambda x:np.radians(4+.55*tspan(x)),.081 if j==0 else .076,
                      rig=rig if active else "chassis",n=120 if active else 31,m=120)
        for s in (-1,1):
            x=s*(ci+.022)
            _tube(ctx,f"Front flap | link clevis {s:+d} {j+1}","B15" if s<0 else "B16",
                  [(x,lead(x)-.031,base(x)+.002),(x,lead(x)-.047,base(x)+.016),
                   (x,lead(x)-.061,base(x)+.018)],.0042,"titanium",
                  rig="flap_fl" if s<0 else "flap_fr",samples=17,sides=12)
    for s in (-1,1):
        pid="B13" if s<0 else "B14"
        x=s*(half-.006)
        yz=[(2.74,.168),(2.715,.232),(2.596,.263),(2.489,.258),(2.403,.265),
            (2.324,.221),(2.269,.148),(2.294,.128),(2.424,.135),(2.61,.146)]
        _plate(ctx,f"Front wing | flowing endplate {s:+d}",pid,[(x,y,z) for y,z in yz],
               (.012,0,0),"carbon",samples=112)
        top=[(s*.656,2.637,.150),(s*.73,2.598,.142),(s*.841,2.512,.138),
             (s*.889,2.39,.143),(s*.878,2.253,.147),(s*.825,2.197,.151),
             (s*.713,2.219,.162),(s*.659,2.302,.16)]
        _plate(ctx,f"Front wing | outboard footplate {s:+d}",pid,top,(0,0,.008),"carbon",samples=104)
        _tube(ctx,f"Front wing | footplate rolled tip {s:+d}",pid,top[2:6],
              [.004,.007,.008,.004],"carbon_edge",samples=56)
        pylon=[(s*.078,2.798,.159),(s*.076,2.783,.213),(s*.080,2.664,.246),
               (s*.081,2.595,.228),(s*.077,2.652,.158)]
        _plate(ctx,f"Front wing | nose pylon {s:+d}","B17",pylon,(.014,0,0),"carbon",samples=68)
        actuator="B15" if s<0 else "B16"
        _section(ctx,f"Front wing | actuator fairing {s:+d}",actuator,
                 [[2.551,s*.153,.009,.182,.195,.67,0],[2.58,s*.153,.016,.179,.211,.6,0],
                  [2.658,s*.153,.014,.170,.202,.59,0],[2.692,s*.153,.005,.171,.184,.75,0]],
                 "carbon",46,30)
        _tube(ctx,f"Front wing | actuator piston {s:+d}",actuator,
              [(s*.153,2.594,.196),(s*.153,2.564,.204),(s*.153,2.53,.21)],.0032,"metal",
              samples=25,sides=12)
        for k in range(2):
            _oval(ctx,f"Front wing | endplate attachment {s:+d} {k+1}",pid,
                  (x+s*.007,2.5+k*.11,.174+k*.012),(.0018,.0036,.0036),"titanium",n=10,m=16)
    span=wr["profile_span_m"]/2
    moving=wr["moving_span_m"]/2
    def rear_curve(x): return (np.abs(x)/span)**1.8
    def main_r_le(x): return wr["leading_y_m"]-.042*rear_curve(x)
    def main_r_ch(x): return .248-.031*rear_curve(x)
    def main_r_z(x): return wr["mainplane_leading_z_m"]+.042*rear_curve(x)
    _foil(ctx,"Rear wing | fixed spoon mainplane","B18",(-span,span),main_r_le,main_r_ch,
          main_r_z,lambda x:np.radians(8.5+2.3*rear_curve(x)),.103,n=252,m=168)
    for j in range(2):
        def lead(x):
            return (-2.102 if j==0 else -2.230)-(.013 if j==0 else .005)*rear_curve(x)
        def chord(x):
            return (.152 if j==0 else .101)-(.017 if j==0 else .010)*rear_curve(x)
        def height(x):
            return (.859 if j==0 else .896)+(.027 if j==0 else .018)*rear_curve(x)
        for lo,hi,active,label in ((-span,-moving-.001,False,"left shoulder"),
                                    (-moving+.001,moving-.001,True,"coupled span"),
                                    (moving+.001,span,False,"right shoulder")):
            _foil(ctx,f"Rear wing | {'middle' if j==0 else 'aft'} {label}",
                  ("B19" if j==0 else "B20") if active else "B18",(lo,hi),lead,chord,height,
                  lambda x:np.radians(7+.5*rear_curve(x)),.085 if j==0 else .075,
                  rig="flap_rear" if active else "chassis",n=210 if active else 21,m=128)
    for s in (-1,1):
        x=s*.581
        yz=[(-1.931,.879),(-2.028,.913),(-2.232,.935),(-2.324,.933),
            (-2.324,.863),(-2.296,.765),(-2.265,.619),(-2.222,.492),
            (-2.156,.448),(-2.112,.464),(-2.117,.593),(-2.062,.730),(-1.985,.804)]
        _plate(ctx,f"Rear wing | simple curved endplate {s:+d}","B21",[(x,y,z) for y,z in yz],
               (.015,0,0),"satin",samples=140)
        _tube(ctx,f"Rear wing | endplate edge {s:+d}","B21",
              [(x+s*.005,-1.938,.873),(x+s*.005,-2.033,.912),(x+s*.005,-2.232,.934),
               (x+s*.005,-2.317,.932)],.0027,"carbon_edge",samples=74,sides=12)
        for k in range(2):
            _oval(ctx,f"Rear wing | hinge pin {s:+d} {k+1}","B21",
                  (x+s*.008,-2.23+.11*k,.904-.029*k),(.0025,.0048,.0048),"titanium",n=12,m=16)
        brace=[(s*.049,-1.82,.375),(s*.055,-1.885,.535),(s*.062,-1.955,.691),
               (s*.067,-2.04,.819),(s*.068,-2.113,.835),(s*.067,-2.071,.745),
               (s*.048,-1.992,.438),(s*.047,-1.926,.382)]
        _plate(ctx,f"Rear wing | support pylon {s:+d}","B23",brace,(.013,0,0),"carbon",samples=88)
        _tube(ctx,f"Rear wing | lower tension brace {s:+d}","B23",
              [(s*.042,-2.131,.399),(s*.215,-2.135,.405),(s*.439,-2.166,.432),(s*.57,-2.166,.459)],
              [.007,.006,.005,.004],"carbon_edge",samples=54,sides=12)
    _section(ctx,"Rear wing | central adjuster fairing","B22",
             [[-2.231,0,.007,.905,.932,.64,0],[-2.202,0,.018,.905,.955,.58,0],
              [-2.102,0,.021,.881,.938,.63,0],[-2.02,0,.014,.848,.901,.67,0],
              [-1.984,0,.003,.843,.867,.76,0]],"satin",92,40)
    _tube(ctx,"Rear wing | actuator ram","B22",
          [(0,-2.153,.916),(0,-2.194,.911),(0,-2.228,.905)],.0055,"metal",samples=42,sides=16)
    for s in (-1,1):
        _tube(ctx,f"Rear wing | paired flap link {s:+d}","B20",
              [(s*.393,-2.215,.882),(s*.393,-2.226,.9),(s*.393,-2.242,.908)],
              [.0028,.0035,.003],"titanium",rig="flap_rear",samples=27,sides=10)


def build(ctx):
    _floor(ctx)
    _nose_and_tub(ctx)
    _sidepods(ctx)
    _deck(ctx)
    _cockpit(ctx)
    _halo_and_mirrors(ctx)
    _wings(ctx)
