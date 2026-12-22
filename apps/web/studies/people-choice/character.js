import * as T from 'three'

// B · 작은 숲길 탐험가. An opt-in study on a clone of Walker.glb.
// Keep all thirteen animation pivots and use their native local -Z forward.
export function dress(group){
  const joint=name=>group.getObjectByName(name)
  const hips=joint('Hips'),body=joint('Spine'),head=joint('Head')
  group.traverse(o=>{if(o.isMesh&&o.name.endsWith('Form'))o.visible=false})
  const mat=(color,roughness=.82,metalness=0)=>new T.MeshStandardMaterial({color,roughness,metalness})
  const coral=mat(0xff643d),flame=mat(0xff8150),rib=mat(0xc5412d),hem=mat(0xe45235)
  const cream=mat(0xffefcd),white=mat(0xfff9ed),sun=mat(0xffb326),brass=mat(0xf3a038,.32,.27)
  const pine=mat(0x12505a),teal=mat(0x19777c),mint=mat(0x82d2bb),dark=mat(0x122933)
  const denim=mat(0x253649),denim2=mat(0x374d61),stitched=mat(0x58707d),sole=mat(0x57382c)
  const skin=mat(0xffbc89,.68),rose=mat(0xef826b),lip=mat(0x903b37)
  const hair=mat(0x3a221f,.66),fringe=mat(0x532e21),eyes=mat(0x281b21,.22)
  const sphere=new T.SphereGeometry(1,28,18)
  function add(node,geo,material,x=0,y=0,z=0){
    const m=new T.Mesh(geo,material)
    m.castShadow=m.receiveShadow=true
    m.position.set(x,y,z)
    node.add(m)
    return m
  }
  function oval(node,m,x,y,z,a,b,c,rz=0,rx=0){
    const o=add(node,sphere,m,x,y,z)
    o.scale.set(a,b,c)
    o.rotation.set(rx,0,rz)
    return o
  }
  // Round an indexed box around an inset cuboid. The face normals meet
  // across all six panels; no external texture or font is needed.
  function padded(node,m,x,y,z,w,h,d,r){
    const g=new T.BoxGeometry(w,h,d,10,10,10)
    const p=g.attributes.position,n=g.attributes.normal
    const limit=new T.Vector3(w/2-r,h/2-r,d/2-r),min=limit.clone().negate()
    const v=new T.Vector3(),q=v.clone()
    for(let i=0;i<p.count;i++){
      v.fromBufferAttribute(p,i)
      q.copy(v).clamp(min,limit)
      v.sub(q).normalize()
      n.setXYZ(i,v.x,v.y,v.z)
      q.addScaledVector(v,r)
      p.setXYZ(i,q.x,q.y,q.z)
    }
    return add(node,g,m,x,y,z)
  }
  function cord(node,m,r,points,loop=false){
    const path=new T.CatmullRomCurve3(points.map(v=>new T.Vector3(...v)),loop)
    return add(node,new T.TubeGeometry(path,Math.max(10,points.length*4),r,7,loop),m)
  }
  // Sections are ordered from bottom to top. Round shoulders, folds, cuffs
  // and soles share the same construction with independent width and depth.
  function cut(node,m,rows){
    const p=[],indices=[],steps=32
    for(const [y,w,d,z=0,x=0] of rows){
      const base=p.length/3
      for(let i=0;i<steps;i++){
        const a=2*Math.PI*i/steps
        p.push(x+w*Math.sin(a),y,z+d*Math.cos(a))
        if(base){
          const j=base+i,k=base+(i+1)%steps
          indices.push(j-steps,k-steps,k,j-steps,k,j)
        }
      }
    }
    const end=p.length/3-steps
    for(let i=1;i<steps-1;i++)indices.push(0,i+1,i,end,end+i,end+i+1)
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(p,3))
    g.setIndex(indices)
    g.computeVertexNormals()
    return add(node,g,m)
  }
  // Padded jacket and the darker edge of a folded hood.
  oval(hips,denim,0,.008,.003,.184,.116,.123)
  cut(body,coral,[[-.104,.155,.117],[-.085,.183,.137],[-.054,.187,.138],
    [-.042,.195,.145],[.012,.205,.153],[.065,.19,.148],[.16,.183,.139],
    [.265,.196,.147,-.007],[.357,.21,.146,-.009],[.415,.208,.122],
    [.448,.17,.106],[.468,.11,.083]])
  cut(body,hem,[[-.106,.157,.119],[-.095,.183,.14],[-.057,.186,.14],[-.052,.18,.136]])
  cut(body,skin,[[.415,.08,.08],[.565,.079,.073,-.012]])
  oval(body,rib,0,.438,.086,.206,.084,.126)
  oval(body,flame,0,.461,.084,.211,.083,.128)
  oval(body,coral,0,.47,.016,.174,.059,.15)
  cord(body,hem,.012,[[-.16,.464,.123],[-.127,.51,.183],[0,.527,.203],[.127,.51,.183],[.16,.464,.123]])
  // The curved pocket follows the front of the sweatshirt.
  oval(body,hem,0,.048,-.119,.148,.089,.043)
  oval(body,coral,0,.055,-.12,.145,.082,.044)
  cord(body,flame,.003,[[-.114,.072,-.148],[-.062,.126,-.141],[0,.137,-.134],[.062,.126,-.141],[.114,.072,-.148]])
  // Fitted pack. The highest part of the handle tucks into the hood.
  cord(body,pine,.014,[[-.047,.363,.176],[-.045,.415,.179],[0,.433,.178],[.045,.415,.179],[.047,.363,.176]])
  padded(body,dark,0,.194,.159,.328,.389,.145,.06)
  padded(body,teal,0,.199,.205,.335,.384,.158,.068)
  padded(body,pine,0,.16,.238,.34,.30,.115,.051)
  padded(body,teal,0,.182,.247,.329,.279,.112,.05)
  padded(body,pine,0,.061,.225,.331,.096,.158,.045)
  padded(body,teal,0,.315,.249,.339,.151,.127,.056)
  cord(body,mint,.004,[[-.153,.273,.277],[-.133,.259,.301],[0,.251,.31],[.133,.259,.301],[.153,.273,.277]])
  padded(body,cream,0,.14,.296,.261,.159,.072,.034)
  cord(body,sole,.004,[[-.121,.18,.315],[-.094,.187,.328],[0,.188,.333],[.094,.187,.328],[.121,.18,.315]])
  padded(body,brass,.085,.182,.337,.023,.018,.012,.005)
  cord(body,sun,.005,[[.086,.181,.341],[.098,.157,.352],[.094,.147,.351],[.082,.158,.347],[.086,.181,.341]])
  // Original woodland badge: two mint leaves on a round golden patch.
  oval(body,sun,0,.318,.312,.047,.047,.007)
  oval(body,cream,0,.318,.317,.04,.04,.006)
  cord(body,pine,.003,[[0,.293,.325],[0,.312,.325],[.005,.33,.325]])
  oval(body,teal,-.011,.317,.326,.016,.008,.004,-.55)
  oval(body,pine,.012,.328,.326,.015,.009,.004,.66)
  for(let i=-4;i<=4;i++)oval(body,hem,i*.019,.094,.333,.005,.0018,.0015)
  // Face, hair and an angled cap. Scalp wraps around the nape, while the
  // jaw is clear of the collar when the Walker head turns.
  oval(head,hair,0,.135,.031,.178,.174,.166)
  oval(head,skin,0,.114,-.017,.161,.159,.151)
  oval(head,skin,0,.073,-.033,.149,.112,.139)
  for(let k=-3;k<=3;k++){
    const theta=k*.412
    oval(head,k%2?hair:fringe,.133*Math.sin(theta),.065+.012*Math.cos(3*theta),
      .028+.125*Math.cos(theta),.064,.076,.049,-theta*.36)
  }
  for(const s of [-1,1]){
    oval(head,skin,.157*s,.091,-.012,.034,.045,.028)
    oval(head,rose,.165*s,.091,-.033,.017,.027,.009)
    oval(head,hair,.146*s,.166,-.071,.034,.079,.034,.19*s)
    oval(head,eyes,.061*s,.102,-.163,.0155,.024,.011)
    oval(head,white,.061*s-.004,.112,-.173,.0046,.0055,.0024)
    oval(head,rose,.095*s,.065,-.141,.024,.011,.005).rotation.y=-s*.65
    cord(head,hair,.005,[[.041*s,.145,-.163],[.059*s,.151,-.156],[.078*s,.147,-.148]])
  }
  oval(head,skin,0,.072,-.171,.012,.01,.008)
  cord(head,lip,.0038,[[-.032,.043,-.166],[-.017,.032,-.169],[0,.028,-.169],[.017,.032,-.169],[.032,.043,-.166]])
  for(let i=-2;i<=2;i++)oval(head,i===0?fringe:hair,i*.048,.205-.009*Math.cos(i),-.136+.008*i*i,
    .039,.046+.011*Math.sin(i*2),.031,.57)
  cut(head,pine,[[.198,.185,.186],[.209,.19,.19],[.231,.19,.191],
    [.263,.18,.181],[.291,.16,.16],[.32,.113,.11],[.334,.064,.062],[.338,.018,.018]])
  cut(head,teal,[[.193,.183,.185],[.197,.191,.191],[.215,.192,.193],[.218,.186,.19]])
  oval(head,teal,0,.201,-.172,.175,.018,.123,0,-.09)
  oval(head,sun,0,.341,0,.024,.011,.024)
  for(let i=0;i<6;i++){
    const a=(i+.5)*Math.PI/3
    cord(head,teal,.0018,[[.219,.19],[.26,.182],[.293,.158],[.319,.115],[.336,.049],[.34,.019]]
      .map(([y,r])=>[r*Math.sin(a),y,r*Math.cos(a)]))
  }
  padded(head,cream,0,.251,-.18,.074,.04,.017,.007).rotation.x=-.32
  oval(head,sun,0,.255,-.19,.012,.012,.005)
  padded(head,dark,0,.216,.19,.105,.031,.013,.005)
  padded(head,brass,.02,.215,.199,.028,.026,.009,.004)
  for(const [s,side] of [[-1,'L'],[1,'R']]){
    const arm=joint('Upper'+side),elbow=joint('Lower'+side)
    const thigh=joint('Thigh'+side),shin=joint('Shin'+side),shoe=joint('Shoe'+side)
    cord(body,pine,.027,[[s*.137,.334,.182],[s*.165,.441,.086],[s*.155,.464,-.034],
      [s*.143,.408,-.117],[s*.14,.296,-.122],[s*.151,.145,-.10],[s*.173,.11,.015],[s*.161,.114,.128]])
    cord(body,cream,.005,[[s*.042,.446,-.125],[s*.05,.39,-.162],[s*.053,.339,-.164],[s*.058,.295,-.162]])
    oval(body,brass,s*.058,.286,-.162,.007,.013,.007)
    cut(arm,coral,[[-.335,.059,.06,0,s*.048],[-.28,.077,.082,0,s*.048],
      [-.16,.08,.082,0,s*.042],[-.066,.09,.093,0,s*.031],
      [.006,.089,.087,0,s*.013],[.053,.067,.067],[.074,.034,.039]])
    oval(arm,flame,s*.036,-.255,.007,.081,.035,.078,s*.21)
    cut(elbow,coral,[[-.256,.049,.05],[-.222,.069,.069],[-.19,.065,.067],
      [-.15,.073,.077],[-.065,.077,.079],[.008,.072,.078],[.045,.046,.05]])
    cut(elbow,rib,[[-.275,.046,.049],[-.268,.053,.055],[-.232,.055,.057]])
    oval(elbow,skin,0,-.326,-.008,.044,.074,.054)
    oval(elbow,skin,-s*.026,-.32,-.046,.022,.04,.024,0,.4)
    cut(thigh,denim,[[-.48,.062,.066],[-.407,.081,.082],[-.28,.085,.098,.004],
      [-.114,.096,.111],[-.014,.097,.109],[.048,.083,.088]])
    cut(shin,denim,[[-.357,.054,.06],[-.33,.069,.07],[-.3,.064,.066],
      [-.227,.071,.079,.012],[-.106,.078,.086,.009],[.006,.08,.085],[.045,.058,.058]])
    cut(shin,denim2,[[-.363,.058,.063],[-.356,.066,.067],[-.32,.07,.073]])
    cord(shin,stitched,.0023,[[s*.078,-.017,.004],[s*.079,-.14,.01],[s*.071,-.255,.01],[s*.065,-.316,.008]])
    cut(shin,cream,[[-.439,.05,.055],[-.346,.052,.056]])
    cut(shin,coral,[[-.387,.053,.057],[-.378,.053,.057]])
    cut(shoe,sole,[[-.093,.068,.151,-.062],[-.082,.076,.159,-.062]])
    cut(shoe,cream,[[-.083,.076,.159,-.062],[-.073,.08,.161,-.062],[-.046,.078,.159,-.062]])
    cut(shoe,teal,[[-.049,.076,.157,-.062],[-.023,.074,.151,-.061],
      [-.006,.07,.128,-.04],[.027,.063,.084,.001]])
    oval(shoe,white,0,-.025,-.161,.058,.027,.054)
    padded(shoe,coral,0,.005,.088,.042,.052,.014,.006)
    for(let j=0;j<3;j++){
      const zh=-.076-.027*j,yh=.027-.009*j
      cord(shoe,cream,.004,[[-.041,yh-.009,zh],[0,yh,zh],[.041,yh-.009,zh]])
    }
  }
  return group
}
