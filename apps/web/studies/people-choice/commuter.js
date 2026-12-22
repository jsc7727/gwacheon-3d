// C. Offline commuter fitting, negative Z forward. Only transform a clone.
import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

export function dress(group){
  const joint=id=>group.getObjectByName(id)
  group.traverse(o=>{if(o.isMesh&&o.name.endsWith('Form'))o.visible=false})
  const halves=[-1,1],pi=Math.PI,tau=pi*2
  const buckets=new Map()
  let parent
  function use(id){
    parent=joint(id)
    if(!parent)throw Error('Missing Walker joint '+id)
    if(!buckets.has(parent))buckets.set(parent,new Map())
  }
  // Bake local transforms, then combine cloth panels, seams and hardware at
  // each joint. Materials differ by surface response rather than every tint.
  const mats=[.88,.52,.25,.75].map((roughness,i)=>new T.MeshStandardMaterial({
    vertexColors:true,roughness,metalness:i===2?.55:0
  }))
  function add(g,c,kind=0){
    if(g.index){const original=g;g=g.toNonIndexed();original.dispose()}
    g.deleteAttribute('uv')
    if(!g.attributes.normal)g.computeVertexNormals()
    const rgb=new T.Color(c)
    const p=g.attributes.position
    const arr=new Float32Array(p.count*3)
    for(let i=0;i<p.count;i++){
      const x=p.getX(i),y=p.getY(i),z=p.getZ(i)
      const v=kind===0?1+.036*Math.sin(x*360+y*271+z*108)*Math.cos(z*203-x*96):1
      arr[i*3]=rgb.r*v;arr[i*3+1]=rgb.g*v;arr[i*3+2]=rgb.b*v
    }
    g.setAttribute('color',new T.BufferAttribute(arr,3))
    const pool=buckets.get(parent)
    if(!pool.has(kind))pool.set(kind,[])
    pool.get(kind).push(g)
  }
  function egg(c,x,y,z,w,h,d,rz=0,kind=1){
    add(new T.SphereGeometry(1,18,12).scale(w,h,d).rotateZ(rz).translate(x,y,z),c,kind)
  }
  function box(c,x,y,z,w,h,d,r=.002,rz=0,kind=0){
    add(new RoundedBoxGeometry(w,h,d,2,r).rotateZ(rz).translate(x,y,z),c,kind)
  }
  function mesh(c,pts,ix,kind=0){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(pts,3))
    g.setIndex(ix);g.computeVertexNormals();add(g,c,kind)
  }
  // Swept seam or tapered lock of hair.
  function line(c,r,nodes,kind=0,tip=1){
    const curve=new T.CatmullRomCurve3(nodes.map(a=>new T.Vector3(...a)))
    const n=nodes.length===2?1:nodes.length*3
    const g=new T.TubeGeometry(curve,n,r,6,false)
    if(tip!==1){
      const pos=g.attributes.position,v=new T.Vector3()
      for(let i=0;i<=n;i++){
        const centre=curve.getPointAt(i/n),scale=1-(1-tip)*(i/n)**1.65
        for(let j=i*7;j<i*7+7;j++){
          v.fromBufferAttribute(pos,j).lerp(centre,1-scale)
          pos.setXYZ(j,v.x,v.y,v.z)
        }
      }
    }
    add(g,c,kind)
  }
  function panel(c,rows,power=1,fold=0,kind=0,shape=null,N=32){
    rows=rows.slice().sort((a,b)=>a[0]-b[0])
    const pts=[],ix=[],signed=n=>Math.sign(n)*Math.abs(n)**power
    for(const [i,[y,w,d,z=0,x=0]] of rows.entries()){
      for(let j=0;j<N;j++){
        const a=tau*j/N,s=Math.sin(a),b=Math.cos(a)
        const crease=fold*(Math.sin(a*7+7*y)+.54*Math.sin(a*13-y*24)+.26*Math.sin(19*a+35*y))
        const v=[x+signed(s)*(w+crease),y+fold*Math.sin(3*a+y*22),z-signed(b)*(d+crease)]
        if(shape)shape(v,a,i)
        pts.push(...v)
        if(i){
          const k=(i-1)*N+j,l=(i-1)*N+(j+1)%N
          ix.push(k,k+N,l,l,k+N,l+N)
        }
      }
    }
    // Separate caps avoid pulling side normals into the end plane.
    for(const top of [0,1]){
      const start=pts.length/3,first=top?(rows.length-1)*N:0
      pts.push(...pts.slice(first*3,(first+N)*3))
      for(let j=1;j<N-1;j++)ix.push(start,start+j+top,start+j+1-top)
    }
    mesh(c,pts,ix,kind)
  }
  // Global sizing leaves all of Walker's local transforms intact.
  group.scale.setScalar(.943)
  const ink=0x192535,navy=0x293849,lapel=0x33465a,edge=0x445469
  const wool=0x212c39,crease=0x303b48,sky=0xa8d0e6,pearl=0xe3f2f7
  const skin=0xe1a586,cheek=0xda9178,lip=0xab5e56,hair=0x201c1e
  const ivory=0xeee4cf,leather=0xc3ac8a,gold=0xc69755,shoe=0x271f21
  function patch(color,rows,kind=0){
    const pts=[],ix=[]
    for(const [a,b] of rows){
      const k=pts.length/3
      pts.push(...a,...b)
      if(k)ix.push(k-2,k,k-1,k-1,k,k+1)
    }
    // Lapels and the leather handle have two finished sides.
    mesh(color,pts,ix,kind)
    mesh(color,pts,ix.slice().reverse(),kind)

  }
  use('Hips')
  panel(wool,[[-.084,.115,.083,.007],[-.061,.165,.114,.011],[-.01,.179,.126,.011],
    [.064,.159,.102,.003],[.165,.132,.091]],.94,.001)
  use('Spine')
  // Rounded lower panels, soft waist suppression and a lightly padded shoulder.
  panel(navy,[[-.147,.183,.144,.009],[-.139,.188,.146,.009],[-.069,.184,.141,.009],
    [.022,.167,.122,.004],[.126,.147,.102,.003],[.219,.157,.11,-.002],
    [.285,.174,.126,-.011],[.325,.18,.13,-.012],[.38,.191,.12,-.009],
    [.413,.209,.096,-.003],[.44,.186,.083],[.465,.112,.071],[.48,.074,.067]],.92,.00145)
  panel(skin,[[.414,.055,.055,-.006],[.46,.048,.05,-.006],[.536,.047,.05,-.013],[.589,.06,.065,-.013]],1,0,3)
  // Each strip follows the chest rather than a flat decal.
  const opening=[
    [.127,.004,.036,-.106,-.102],[.219,.025,.068,-.118,-.106],
    [.285,.039,.092,-.143,-.125],[.325,.046,.111,-.15,-.125],
    [.38,.054,.122,-.137,-.109],[.404,.061,.1,-.119,-.093],
    [.414,.064,.116,-.112,-.095],[.44,.067,.102,-.099,-.08],
    [.463,.061,.078,-.081,-.066]]
  for(const s of halves){
    patch(sky,opening.map(([y,w,,z])=>[[0,y,z-.001],[s*w,y,z+.002]]))
    patch(lapel,opening.map(([y,w,b,z,q])=>[[s*w,y,z-.004],[s*b,y,q-.006]]))
    line(ink,.0018,opening.map(([y,w,,z])=>[s*w,y,z-.005]))
    line(edge,.0012,opening.map(([y,,w,,z])=>[s*w,y,z-.007]))
    patch(0xc6e0ed,[
      [[s*.038,.371,-.149],[s*.04,.371,-.149]],
      [[s*.017,.42,-.117],[s*.069,.426,-.111]],
      [[s*.028,.46,-.092],[s*.061,.466,-.087]],
      [[s*.051,.483,-.037],[s*.062,.481,-.036]]])
    // Pocket welts, the two back darts and the shoulder seams.
    line(ink,.005,[[s*.069,.011,-.113],[s*.105,.02,-.094],[s*.15,.036,-.053]])
    line(lapel,.004,[[s*.069,.006,-.113],[s*.105,.015,-.094],[s*.15,.031,-.053]])
    line(ink,.0015,[[s*.113,-.141,.132],[s*.089,.007,.111],[s*.071,.135,.096],
      [s*.086,.27,.102],[s*.118,.382,.096],[s*.165,.43,.064]])
    line(edge,.0014,[[s*.079,.475,.042],[s*.14,.46,.034],[s*.195,.435,.019]])
  }
  patch(skin,[[[-.002,.403,-.125],[.002,.403,-.125]],
    [[-.033,.447,-.103],[.033,.447,-.103]],[[-.039,.473,-.066],[.039,.473,-.066]]],3)
  line(0x799fbd,.0013,opening.slice(0,6).map(([y,,,z])=>[.003,y,z-.003]))
  for(const k of [2,4]){
    const [y,,,z]=opening[k]
    egg(pearl,0,y,z-.004,.0042,.0042,.0025)
  }
  line(ink,.0016,[[.014,-.142,-.14],[.008,-.071,-.134],[0,.02,-.122],[0,.127,-.108]])
  for(const [y,z] of [[.124,-.108],[.043,-.12]])egg(ink,.002,y,z,.009,.009,.004)
  line(ink,.0016,[[0,-.14,.156],[0,-.045,.146],[0,.133,.108],[0,.25,.122],[0,.38,.113],[0,.465,.071]])
  panel(ink,[[.451,.093,.08],[.464,.078,.077],[.484,.066,.07]],.93)
  for(const [side,s] of [['L',-1],['R',1]]){
    use('Upper'+side)
    panel(navy,[[-.349,.046,.051,.008,.047*s],[-.301,.058,.064,.005,.048*s],
      [-.267,.059,.062,.004,.048*s],[-.245,.056,.059,.002,.046*s],
      [-.208,.063,.068,.003,.04*s],[-.106,.067,.074,.006,.03*s],
      [-.036,.072,.083,.002,.02*s],[.01,.065,.076,.002,.01*s],
      [.037,.045,.056,0,-.004*s],[.045,.023,.033,0,-.016*s]],.96,.0014)
    use('Lower'+side)
    panel(navy,[[-.255,.046,.047,-.011],[-.246,.049,.05,-.01],
      [-.141,.054,.055,-.007,.006*s],[-.075,.054,.059,-.001,.008*s],
      [-.049,.06,.063,.004,.007*s],[-.024,.057,.061,.006,.008*s],
      [.009,.06,.064,.006],[.047,.041,.049]],.96,.0018)
    panel(sky,[[-.272,.043,.043,-.01],[-.248,.045,.045,-.01]])
    for(let i=0;i<3;i++)egg(ink,s*.046,-.233+i*.016,.004,.003,.0054,.0054,0,2)
    // Relaxed hand. Four fingertips curl toward the palm, thumb forward.
    panel(skin,[[-.351,.02,.032,-.007,-.005*s],[-.325,.021,.041,-.009,-.005*s],
      [-.301,.023,.037,-.01,-.004*s],[-.278,.023,.029,-.009],[-.25,.027,.027,-.009]],.84,0,3)
    for(let i=0;i<4;i++){
      const z=-.037+i*.018,y=[-.393,-.4,-.393,-.381][i]
      line(skin,.009,[[-.005*s,-.325,z],[-.007*s,-.353,z+.002],[-.013*s,y+.012,z+.004],[-.019*s,y,z+.002]],3,.76)
      egg(skin,-.019*s,y,z+.002,.007,.007,.0065,0,3)
    }
    line(skin,.012,[[0,-.297,-.027],[-.012*s,-.318,-.048],[-.02*s,-.35,-.052]],3,.7)
    egg(skin,-.02*s,-.35,-.052,.009,.009,.009,0,3)
    use('Thigh'+side)
    panel(wool,[[-.474,.065,.069,.004],[-.427,.073,.081],[-.392,.074,.079,-.002],
      [-.333,.076,.085],[-.176,.089,.101,.006],[-.079,.095,.116,.01],
      [.014,.094,.113,.009],[.06,.083,.088]],.86,.0016)
    line(crease,.0015,[[0,-.423,-.081],[0,-.334,-.085],[0,-.18,-.096],[0,-.099,-.105]])
    use('Shin'+side)
    panel(wool,[[-.424,.067,.074,-.007],[-.417,.069,.076,-.008],[-.392,.07,.077,-.006],
      [-.369,.068,.073,.003],[-.334,.07,.078,.005],[-.214,.072,.081,.008],
      [-.103,.074,.082,.008],[-.036,.073,.075,.003],[.017,.071,.079],[.053,.062,.061]],.88,.0015)
    line(crease,.0014,[[0,-.411,-.085],[0,-.363,-.07],[0,-.218,-.074],[0,-.036,-.074],[0,.026,-.077]])
    use('Shoe'+side)
    box(0x17191c,0,-.078,.036,.096,.03,.08,.009,0,1)
    panel(0x17191c,[[-.093,.046,.075,-.115],[-.088,.058,.091,-.11],[-.076,.062,.137,-.061],
        [-.066,.061,.139,-.061]],.73,0,1)
    panel(shoe,[[-.067,.06,.138,-.061],[-.047,.06,.137,-.061],
      [-.028,.056,.122,-.05],[-.008,.055,.095,-.025],[.028,.046,.062]],.76,0,1)
    line(0x523d35,.0025,[[-.05,-.038,-.114],[-.045,-.046,-.165],[0,-.047,-.186],[.045,-.046,-.165],[.05,-.038,-.114]],1)
    box(gold,0,-.012,-.117,.054,.006,.007,.002,0,2)
  }

  use('Head')
  panel(skin,[[-.005,.021,.034,-.052],[.003,.037,.054,-.043],[.021,.054,.068,-.032],
    [.045,.069,.079,-.023],[.077,.079,.087,-.017],[.099,.08,.09,-.012],
    [.125,.079,.091,-.011],[.153,.077,.091,-.009],[.184,.07,.076,-.007],
    [.211,.045,.053],[.222,.019,.023]],.91,0,3,null,48)
  // Almond-shaped eyes, warm skin, and a softly defined bridge of the nose.
  for(const s of halves){
    egg(skin,s*.079,.073,-.005,.013,.023,.012,0,3)
    egg(gold,s*.083,.054,-.016,.005,.006,.005,0,2)
    egg(0xf1ddd1,s*.032,.091,-.096,.014,.005,.0035,.045*s,3)
    egg(0x311f20,s*.032,.092,-.099,.0054,.005,.002,0,1)
    line(0x372225,.0016,[[.018*s,.091,-.102],[.031*s,.097,-.1],[.044*s,.095,-.093],[.049*s,.094,-.09]],1,.35)
    line(0x3a2525,.0026,[[.016*s,.111,-.101],[.031*s,.116,-.098],[.042*s,.116,-.093],[.052*s,.112,-.087]],1,.22)
  }
  panel(skin,[[.051,.012,.007,-.102],[.061,.011,.012,-.106],[.067,.008,.011,-.105],
    [.093,.006,.007,-.1],[.111,.007,.005,-.096]],1,0,3)
  line(lip,.0026,[[-.018,.033,-.098],[-.007,.035,-.104],[0,.034,-.105],[.007,.035,-.104],[.018,.033,-.098]],3,.35)
  egg(0xc37868,0,.03,-.102,.014,.0033,.003,0,3)
  // Rounded bob with a side part, a close-cut nape and longer face framing.
  panel(hair,[[.117,.09,.098,.005],[.151,.095,.108,.005],[.192,.087,.099,.007],
    [.217,.071,.081,.008],[.235,.051,.054,.006],[.243,.023,.025,.004]],1,0,1,
    (v,a,i)=>{if(i===0)v[1]+=.045*Math.cos(a)},48)
  for(let j=0;j<=64;j++){
    const a=.91+(tau-1.82)*j/64,u=Math.sin(a),v=-Math.cos(a)
    const end=-.016+.029*v+.004*Math.cos(1.3*j)
    const dx=.004*Math.cos(j*2.01),dz=.004*Math.sin(j*.76)
    const c=[0x211d20,0x2a2122,0x251f20,0x2c2222,0x241e20][j%5]
    line(c,.0107,[[-.014+u*.034,.233,v*.044],[u*.072,.201,v*.084+.003],
      [u*.091,.143,v*.103+.004],[u*.094+dx,.082,v*.108+.009],
      [u*.094+dx,.033,v*.106+.013],[u*.089+dx,end,v*.1+.008+dz]],1,.53)
  }
  for(const s of halves)for(let j=0;j<10;j++){
    const t=j/10
    line(j%3?hair:0x322728,.0072,[[-.021,.235-t*.056,-.021-t*.045],
      [s*.023-.019,.221-t*.057,-.06-t*.039],[s*.067,.169-t*.043,-.073-t*.006],
      [s*.079,.11-t*.034,-.055-t*.007],[s*.081,.038-t*.044,-.049+t*.009]],1,.19)
  }
  use('Spine')
  // Shoulder bag rests just behind the right elbow, with narrow leather
  // straps, a flap, piping and two little brass strap anchors.
  const h=.032
  box(leather,.172,h,.164,.22,.191,.092,.024,-.105,1)
  box(ivory,.172,h,.172,.219,.19,.098,.024,-.105,1)
  box(0xe3d3bb,.173,h+.034,.214,.219,.109,.026,.012,-.105,1)
  box(ivory,.173,h+.04,.222,.217,.109,.024,.011,-.105,1)
  line(leather,.0025,[[.073,.001,.224],[.087,-.005,.226],[.25,-.021,.226],[.275,-.015,.225]],1)
  box(leather,.173,.023,.232,.036,.074,.013,.005,-.105,1)
  box(gold,.173,.008,.24,.029,.024,.009,.004,-.105,2)
  line(leather,.009,[[.27,.087,.165],[.233,.209,.139],[.193,.363,.117],[.165,.46,.042],
    [.151,.47,-.033],[.151,.379,-.095],[.163,.24,-.045],[.179,.152,.06],[.093,.125,.166]],1)
  line(ivory,.0078,[[.27,.087,.171],[.233,.209,.146],[.193,.363,.124],[.165,.465,.046],
    [.151,.475,-.034],[.151,.38,-.101],[.163,.24,-.05],[.179,.152,.062],[.093,.125,.173]],1)
  for(const [x,y] of [[.093,.128],[.27,.092]])box(gold,x,y,.175,.022,.023,.018,.005,0,2)
  for(const [bone,pool] of buckets)for(const [kind,primitives] of pool){
    const part=new T.Mesh(mergeGeometries(primitives),mats[kind])
    part.name='Commuter_'+bone.name+'_'+kind
    part.castShadow=part.receiveShadow=true
    bone.add(part)
    for(const g of primitives)g.dispose()
  }
  return group
}
