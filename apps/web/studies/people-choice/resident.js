// Fitting D: a local, metre-scale outfit on an independent Walker clone.
// +Y upwards, -Z forwards. Keep the Blender pivots and rest transforms.
import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

export function dress(group){
  const skin=0xe5aa83,shadow=0xc88363,cheek=0xdb9376
  const polo=0x317b73,rib=0x215952,collar=0x256962,edge=0x78a99a
  const chino=0xc2ac88,fold=0xae9571,seam=0x957b5f
  const chalk=0xf3f1e9,sole=0xd9dacf,hair=0x1a1c24,iris=0x281f21
  const signs=[-1,1],parts=new Map(),pi=Math.PI,tau=pi*2
  const material=new T.MeshStandardMaterial({roughness:.82,vertexColors:true})
  const omit=o=>{if(o.isMesh&&/Form$/.test(o.name))o.visible=false}
  group.traverse(omit)
  let batch
  function use(name){
    const bone=group.getObjectByName(name)
    if(!bone)throw Error('Missing Walker pivot '+name)
    batch=[]
    parts.set(bone,batch)
  }
  function add(g,tint){
    g.deleteAttribute('uv')
    if(!g.attributes.normal)g.computeVertexNormals()
    const c=new T.Color(tint),rgb=new Float32Array(3*g.attributes.position.count)
    for(let i=0;i<rgb.length;i+=3)c.toArray(rgb,i)
    g.setAttribute('color',new T.BufferAttribute(rgb,3))
    batch.push(g)
  }
  function surface(c,xyz,idx){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setIndex(idx)
    add(g,c)
  }
  // Rows: height, transverse and sagittal radii, Z centre, X centre.
  // Cross sections change from near-circular to soft rectangular.
  function loft(c,rows,round=1,segments=16,shape=null){
    const xyz=[],faces=[],pow=n=>Math.sign(n)*Math.abs(n)**round
    rows=rows.slice().sort((a,b)=>a[0]-b[0])
    rows.forEach(([h,w,d,z=0,x=0],i)=>{
      for(let j=0;j<segments;j++){
        const a=j*2*Math.PI/segments
        const p=[x+w*pow(Math.sin(a)),h,z-d*pow(Math.cos(a))]
        if(shape)shape(p,a,i)
        xyz.push(...p)
        if(!i)continue
        const u=(i-1)*segments+j,v=(i-1)*segments+(j+1)%segments
        faces.push(u,u+segments,v,v,u+segments,v+segments)
      }
    })
    for(const cap of [0,1]){
      const a=xyz.length/3,b=cap*(rows.length-1)*segments*3
      xyz.push(...xyz.slice(b,b+3*segments))
      for(let j=1;j<segments-1;j++)faces.push(a,a+j+cap,a+j+1-cap)
    }
    surface(c,xyz,faces)
  }
  function oval(c,x,y,z,rx,ry,rz,spin=0,yaw=0){
    const g=new T.SphereGeometry(1,12,8)
    add(g.scale(rx,ry,rz).rotateZ(spin).rotateY(yaw).translate(x,y,z),c)
  }
  function cord(c,r,...pts){
    const path=new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p)))
    add(new T.TubeGeometry(path,pts.length===2?1:pts.length*2,r,6),c)
  }
  // A thin closed woven panel, useful for the pointed collar and pockets.
  function flap(c,points,depth){
    const n=points.length,idx=[]
    const xyz=[...points,...points.map(([x,y,z])=>[x,y,z+depth])].flat()
    const a=new T.Vector3(...points[0])
    const normal=new T.Vector3(...points[1]).sub(a).cross(new T.Vector3(...points[2]).sub(a))
    for(let i=1;i<n-1;i++)idx.push(0,i,i+1,n,n+i+1,n+i)
    for(let i=0;i<n;i++){
      const j=(i+1)%n
      idx.push(i,j+n,j,i,i+n,j+n)
    }
    if(normal.z*depth>0)idx.reverse()
    surface(c,xyz,idx)
  }

  use('Hips')
  loft(fold,[[-.067,.104,.083,.008],[-.052,.152,.1,.012],[-.009,.173,.111,.012],
    [.057,.156,.102,.003],[.093,.154,.095]],.86)
  use('Spine')
  // Curved hem, tapered waist, slight drape over the upper back.
  const drape=(p,a,i)=>{
    const f=Math.max(0,1-i/7)
    const b=.0028*f*Math.sin(5*a+.25*i)
    p[0]+=b*Math.sin(a)
    p[2]-=b*Math.cos(a)
    p[1]-=.009*f*Math.cos(2*a)+.003*f*Math.cos(3*a)
  }
  loft(polo,[[-.051,.173,.123,.004],[-.035,.176,.124,.005],[.001,.174,.122,.004],
    [.035,.173,.122,.005],[.065,.165,.116,.002],[.122,.161,.113],
    [.2,.164,.114,-.003],[.275,.177,.12,-.005],[.325,.188,.124,-.006],
    [.374,.198,.114,-.004],[.407,.207,.102],[.429,.199,.093,.002],
    [.446,.17,.088,.003],[.465,.119,.078,.003],[.47,.067,.064]],.86,24,drape)
  loft(collar,[[-.055,.173,.123,.004],[-.045,.175,.124,.004]],.86,24,drape)
  loft(skin,[[.444,.063,.061,-.006],[.468,.059,.055,-.006],
    [.522,.052,.052,-.008],[.566,.056,.057,-.014]])
  loft(rib,[[.442,.092,.082,.004],[.458,.088,.079,.004],[.475,.079,.073],[.488,.071,.067]],.96,22,
    (p,a)=>{p[1]-=.03*Math.max(0,Math.cos(a))**4})
  // Placket on the curved chest and a small V of skin above it.
  flap(collar,[[-.015,.306,-.132],[.015,.306,-.132],[.015,.384,-.119],[-.015,.384,-.119]],.004)
  flap(collar,[[-.015,.383,-.119],[.015,.383,-.119],[.018,.432,-.097],[-.018,.432,-.097]],.004)
  flap(skin,[[-.035,.461,-.071],[0,.401,-.118],[.035,.461,-.071]],.008)
  for(const [h,z] of [[.325,-.13],[.362,-.126],[.394,-.117]])oval(chalk,0,h,z,.004,.004,.003)
  for(const s of signs){
    flap(collar,[[s*.024,.43,-.112],[s*.051,.381,-.131],[s*.107,.436,-.082],[s*.071,.479,-.039]],.009)
    cord(rib,.0025,[s*.025,.429,-.114],[s*.051,.381,-.131],[s*.107,.436,-.082])
    cord(edge,.0017,[s*.055,.394,-.125],[s*.079,.42,-.105],[s*.098,.437,-.088])
    cord(collar,.0018,[s*.167,.361,.068],[s*.11,.356,.096],[s*.053,.352,.115],[0,.351,.12])
  }

  for(const s of signs){
    const k=s<0?'L':'R'
    use('Upper'+k)
    // Sleeve cap overlaps the sloping shoulder during arm swing.
    loft(polo,[[.039,.042,.054,.005,-.021*s],[.024,.057,.07,.004,-.005*s],
      [-.012,.065,.076,.004,.008*s],[-.062,.067,.075,.005,.015*s],
      [-.11,.064,.07,.001,.024*s],[-.151,.064,.067,0,.029*s],
      [-.173,.063,.066,0,.033*s]],.95,16)
    loft(rib,[[-.184,.061,.064,0,.034*s],[-.176,.064,.066,0,.034*s],[-.16,.064,.067,0,.032*s]])
    loft(edge,[[-.174,.064,.0665,0,.034*s],[-.17,.0645,.067,0,.033*s]])
    loft(skin,[[-.149,.054,.055,0,.031*s],[-.194,.055,.058,-.003,.035*s],
      [-.23,.055,.059,-.004,.041*s],[-.268,.048,.05,.002,.046*s],
      [-.303,.046,.046,.005,s*.048],[-.324,.038,.039,.006,s*.048],[-.341,.018,.022,.005,s*.048]])
    use('Lower'+k)
    loft(skin,[[.038,.027,.031,.005],[.019,.042,.045,.005],[-.006,.047,.048,.004],
      [-.053,.051,.056,-.002,s*.004],[-.089,.049,.055,-.008,s*.005],
      [-.135,.041,.048,-.013,s*.005],[-.213,.028,.036,-.016,s*.003],
      [-.241,.027,.032,-.017],[-.265,.029,.035,-.019,-s*.002],
      [-.293,.031,.045,-.022,-s*.003],[-.331,.03,.043,-.02,-s*.003],
      [-.368,.024,.036,-.019,-s*.009],[-.385,.016,.024,-.022,-s*.016],
      [-.392,.008,.013,-.024,-s*.02]],.94,14)
    oval(skin,.011*s,-.304,-.057,.015,.036,.016,.095*s)
    for(const z of [-.036,-.017])cord(shadow,.0013,[s*.014,-.351,z],[s*.008,-.369,z],[0,-.38,z])

    use('Thigh'+k)
    loft(chino,[[.053,.067,.073,.006,-s*.005],[.009,.085,.101,.014,-s*.002],
      [-.055,.089,.11,.012],[-.12,.086,.101,.004],[-.19,.081,.092,-.004,.003*s],
      [-.315,.071,.08,-.01,.008*s],[-.386,.067,.075,-.011,.004*s],
      [-.42,.066,.073,-.009],[-.45,.061,.069,-.004],[-.476,.044,.05]],.91,16)
    cord(fold,.0023,[.088*s,-.074,.014],[.085*s,-.183,.006],[.078*s,-.308,-.003],[.067*s,-.405,.002])
    cord(seam,.0024,[s*.062,-.111,-.063],[s*.079,-.142,-.036],[s*.084,-.169,-.019])
    cord(seam,.0026,[-.05,-.101,.096],[.002,-.102,.111],[.051,-.101,.094])
    use('Shin'+k)
    loft(chino,[[.056,.054,.061,-.016],[.035,.063,.07,-.011],[.005,.066,.073,-.008],
      [-.017,.065,.071,.001],[-.045,.062,.068,.008],[-.086,.065,.073,.012,s*.004],
      [-.155,.065,.075,.016,s*.007],[-.26,.056,.066,.013,s*.005],
      [-.331,.051,.06,.003],[-.352,.053,.061,.003],[-.374,.051,.059,.004]],.91)
    loft(fold,[[-.391,.052,.06,.004],[-.368,.054,.062,.004]],.91)
    loft(chalk,[[-.446,.041,.046],[-.37,.042,.05]])
    use('Shoe'+k)
    loft(0x9e9787,[[-.093,.053,.132,-.057],[-.088,.059,.139,-.057],[-.08,.06,.14,-.057]],.77)
    loft(sole,[[-.084,.059,.14,-.057],[-.072,.061,.143,-.057],[-.053,.06,.144,-.057]],.77)
    loft(chalk,[[-.056,.059,.141,-.057],[-.038,.06,.14,-.057],[-.023,.053,.125,-.051],
      [-.003,.049,.097,-.033],[.02,.048,.077,-.014],[.04,.045,.061,-.002]],.79)
    for(const q of signs)cord(sole,.003,[q*.054,-.039,-.13],[q*.056,-.029,-.08],[q*.046,.011,-.045])
    for(let j=0;j<4;j++){
      const y=-.009+.007*j,z=-.139+.016*j
      cord(sole,.003,[-.03,y-.006,z],[0,y+.004,z-.004],[.03,y-.006,z])
    }
    oval(collar,0,.004,.062,.03,.019,.005)
  }
  use('Head')
  loft(skin,[[-.02,.024,.034,-.045],[-.012,.04,.052,-.038],
    [.003,.056,.067,-.03],[.024,.072,.083,-.017],[.048,.082,.093,-.009],
    [.073,.091,.099,-.005],[.098,.092,.102,-.002],[.122,.093,.104,-.001],
    [.154,.093,.104],[.184,.085,.097,.003],[.202,.067,.083,.005],
    [.22,.039,.052,.005],[.224,.019,.022]],.9,28)
  for(const s of signs){
    oval(skin,s*.089,.081,-.001,.018,.029,.019,-s*.08)
    oval(cheek,s*.101,.082,-.006,.007,.017,.01)
    oval(skin,s*.101,.076,-.014,.005,.009,.005)
    // Understated cheek plane and almond-shaped eyes. Short upper lid,
    // dark iris with one fixed soft catchlight, gently raised brows.
    oval(cheek,s*.052,.062,-.087,.017,.007,.0028,0,-s*.52)
    oval(0xffedda,s*.037,.091,-.0967,.0175,.009,.004,s*.018,-s*.36)
    oval(iris,s*.036,.091,-.1005,.0095,.0108,.004,s*.018,-s*.33)
    oval(0xfff9ed,s*.036-.002,.095,-.1044,.0026,.0027,.001)
    cord(0x442f2c,.0022,[s*.02,.092,-.103],[s*.033,.1,-.1],[s*.045,.099,-.096],[s*.054,.094,-.09])
    cord(0x2b2426,.0038,[s*.021,.119,-.103],[s*.033,.123,-.101],[s*.045,.122,-.096],[s*.056,.117,-.088])
    oval(shadow,.008*s,.058,-.103,.006,.003,.003)
  }
  loft(skin,[[.054,.006,.005,-.104],[.06,.011,.009,-.106],[.067,.011,.01,-.106],
    [.081,.008,.008,-.102],[.103,.006,.005,-.1]],1,12)
  oval(0xcc806a,0,.027,-.1004,.017,.005,.0024)
  cord(0x874936,.0027,[-.024,.036,-.098],[-.017,.032,-.101],[0,.029,-.103],[.017,.032,-.101],[.024,.036,-.098])
  // The nape, ear line and hairline follow the curved skull. Large locks
  // gather to one side of the part without individual needle-like strands.
  loft(hair,[[.034,.068,.081,.017],[.062,.088,.098,.012],[.103,.098,.107,.008],
    [.145,.102,.112,.004],[.18,.098,.111,-.001],[.207,.083,.1,-.002],
    [.224,.061,.077,-.006],[.235,.032,.042,-.008],[.237,.011,.016,-.008]],.95,32,
    (p,a,i)=>{
      const front=Math.max(0,Math.cos(a))
      p[1]+=(.118*Math.pow(front,.62)+.049*Math.sin(a)**2)*[1,.83,.53,.27,.08,0,0,0,0][i]
      p[0]-=.013*(i/8)**2
      p[1]+=.004*Math.sin(2*a)*Math.sin(pi*i/8)
    })
  for(const s of signs){
    oval(hair,s*.087,.123,-.036,.011,.035,.021,s*.09)
    oval(0x22242c,s*.08,.165,-.046,.018,.041,.032,s*.13)
  }
  // A smoothly tapered, off-centre quiff. The sculpted ends tuck into
  // the temples. Longitudinal edges catch a narrow, dark blue highlight.
  function lock(colour,nodes,width,depth){
    const path=new T.CatmullRomCurve3(nodes.map(p=>new T.Vector3(...p)))
    const pts=[],idx=[],n=12,m=10
    for(let i=0;i<=n;i++){
      const t=i/n,centre=path.getPoint(t),tangent=path.getTangent(t)
      const cross=new T.Vector3(0,0,1).cross(tangent).normalize()
      const axis=tangent.clone().cross(cross)
      const radius=.08+.92*Math.sin(t*pi)**.63
      for(let j=0;j<m;j++){
        const v=centre.clone().addScaledVector(cross,width*radius*Math.cos(tau*j/m))
                              .addScaledVector(axis,depth*radius*Math.sin(tau*j/m))
        pts.push(...v.toArray())
        if(i){
          const k=(i-1)*m+j,l=(i-1)*m+(j+1)%m
          idx.push(k,l,l+m,k,l+m,k+m)
        }
      }
    }
    surface(colour,pts,idx)
  }
  lock(0x1a1e26,[[.03,.19,-.07],[.004,.201,-.097],[-.048,.181,-.091],[-.09,.144,-.043]],.027,.021)
  lock(0x232630,[[.028,.195,-.087],[-.001,.181,-.108],[-.05,.161,-.098],[-.088,.137,-.056]],.016,.014)
  lock(0x1c2027,[[.025,.19,-.092],[.005,.168,-.112],[-.031,.15,-.109],[-.055,.14,-.085]],.01,.008)
  lock(0x1e222a,[[.026,.186,-.083],[.053,.183,-.096],[.075,.16,-.077],[.091,.132,-.04]],.021,.014)
  lock(0x191d25,[[.027,.187,-.087],[.045,.166,-.1],[.063,.15,-.089],[.083,.136,-.062]],.011,.009)
  for(const [bone,geos] of parts){
    const joined=mergeGeometries(geos)
    const mesh=new T.Mesh(joined,material)
    mesh.name='Resident_'+bone.name
    mesh.castShadow=mesh.receiveShadow=true
    bone.add(mesh)
    for(const g of geos)g.dispose()
  }
  return group
}
