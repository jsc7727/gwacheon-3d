// Pullover and cargo joggers. Each visible piece is baked into the local
// metre-space of its original Walker pivot. The caller supplies face/neck.
import * as T from 'three'

const fleece=0xa45642,rib=0x874130,inside=0x633328,patch=0xae604b,stitch=0xbe7058
const cloth=0x344656,flap=0x405466,navy=0x263746,white=0xf7f3eb,skin=0xf3bc94
const sole=0xe2dfd6,stone=0xc7c6ba,hardware=0x504b43
const sides=[-1,1],tau=Math.PI*2
const {sin,cos}=Math
const range=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
const signed=(value,power)=>Math.sign(value)*Math.abs(value)**power

// No texture, shader patch, update callback or private pose state. Detail
// tones and occlusion are vertex colours, including the folds under the hood.
export function outfit(group){
  const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.86})
  const colours=new Map()
  let bone,xyz,rgb,indices
  function finish(){
    if(!bone)return
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
    g.setIndex(indices)
    g.computeVertexNormals()
    g.computeBoundingBox()
    const mesh=new T.Mesh(g,material)
    mesh.name='Hoodie_'+bone.name
    mesh.castShadow=mesh.receiveShadow=true
    bone.add(mesh)
  }
  function use(name){
    finish()
    bone=group.getObjectByName(name)
    if(!bone)throw Error('Missing Walker pivot '+name)
    xyz=[];rgb=[];indices=[]
  }
  function vertex(p,c,t=1){
    if(!colours.has(c))colours.set(c,new T.Color(c))
    const tint=colours.get(c),id=xyz.length/3
    xyz.push(...p)
    rgb.push(tint.r*t,tint.g*t,tint.b*t)
    return id
  }
  function join(a,b,loop=true,reverse=false){
    for(let j=0;j<a.length-(loop?0:1);j++){
      const k=(j+1)%a.length
      if(reverse)indices.push(a[j],a[k],b[j],a[k],b[k],b[j])
      else indices.push(a[j],b[j],a[k],a[k],b[j],b[k])
    }
  }
  // Several independent shells can occupy a joint. Keep sharp cap edges,
  // and continuous radial normals on the fabric side of every ring.
  function loft(colour,rows,n=24,power=.92,shape=null,open=false){
    let previous
    rows.slice().sort((a,b)=>a[0]-b[0]).forEach(([y,w,d,z=0,x=0,ao=1],i)=>{
      const pts=range(n,j=>{
        const a=tau*j/n
        const p=[x+w*signed(sin(a),power),y,z-d*signed(cos(a),power)]
        const k=shape?shape(p,a,i):1
        return vertex(p,colour,ao*(k??1))
      })
      if(previous)join(previous,pts)
      if(i===0||(!open&&i===rows.length-1)){
        const cap=pts.map(id=>vertex(xyz.slice(id*3,id*3+3),colour,ao*.95))
        for(let j=1;j<n-1;j++){
          if(i)indices.push(cap[0],cap[j+1],cap[j])
          else indices.push(cap[0],cap[j],cap[j+1])
        }
      }
      previous=pts
    })
  }
  function tube(c,r,points,steps=points.length*2,taper=0){
    const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)))
    const frame=curve.computeFrenetFrames(steps,false)
    let prev
    for(let k=0;k<=steps;k++){
      const u=k/steps,centre=curve.getPointAt(u),radius=r*(1-taper*u*u)
      const ring=range(6,j=>{
        const angle=j*tau/6
        return vertex(centre.clone().addScaledVector(frame.normals[k],radius*cos(angle))
          .addScaledVector(frame.binormals[k],radius*sin(angle)).toArray(),c)
      })
      if(prev)join(prev,ring,true,true)
      for(let j=1;j<5&&(k===0||k===steps);j++){
        if(k)indices.push(ring[0],ring[j],ring[j+1])
        else indices.push(ring[0],ring[j+1],ring[j])
      }
      prev=ring
    }
  }
  function oval(c,x,y,z,w,h,d,n=12){
    const py=[-.98,-.84,-.5,0,.5,.84,.98]
    loft(c,py.map(f=>{
      const k=Math.sqrt(1-f*f)
      return [y+f*h,w*k,d*k,z,x]
    }),n,1)
  }
  function wrinkles(p,a,fabric,tilt){
    const u=6*a+p[1]*13,crease=sin(u)+.39*sin(11*a-p[1]*28)
    p[0]+=fabric*crease*sin(a)
    p[2]-=fabric*crease*cos(a)
    p[1]+=tilt*(sin(2*a+6*p[1])+.45*cos(3*a-7*p[1]))
    return 1+.035*crease
  }

  use('Hips')
  loft(cloth,[[-.12,.064,.056,.003],[-.102,.127,.081,.006],[-.062,.149,.089,.006],
    [-.018,.161,.099,.008],[.052,.154,.096],[.089,.12,.072]],20,.85)
  use('Spine')
  // Wide waist and dropped shoulders. A short gathered hem stays above the
  // swinging thighs; the folds widen over the elastic waistband.
  function gather(p,a){
    const k=Math.max(0,1-p[1]*6)
    const light=wrinkles(p,a,.0018+.002*k,.0026+.001*k)
    p[1]+=.014*k*Math.abs(cos(a))
    return light
  }
  loft(rib,[[-.054,.176,.132,.002,0,.78],[-.049,.184,.139,.002],
    [-.026,.187,.141,.003],[.005,.188,.142,.003]],40,.84,gather)
  loft(fleece,[[-.012,.187,.141,.004,0,.8],[.002,.202,.154,.003,0,.93],
    [.022,.208,.157,.003],[.044,.208,.157,.002],[.061,.202,.15],
    [.086,.197,.148],[.122,.192,.144],[.205,.195,.144,-.003],
    [.287,.21,.148,-.005],[.345,.216,.142,-.003],[.394,.214,.131,.001],
    [.425,.204,.117,.004],[.446,.182,.104,.004],[.465,.123,.085,.003],
    [.476,.068,.062,.001,0,.73]],36,.9,gather)
  const circ=(rx,rz,y,delta=0)=>range(33,j=>{
    const a=tau*j/32,p=[rx*signed(sin(a),.84),y,.003-rz*signed(cos(a),.84)]
    gather(p,a)
    p[1]+=delta
    return p
  })
  tube(stitch,.0015,circ(.187,.142,-.041),40)
  // Arc-shaped hand openings, a soft lower lip and topstitched side bindings.
  const pocketRows=[[.038,.133,.004],[.049,.145,.009],[.071,.145,.019],
    [.09,.138,.023],[.122,.109,.026],[.158,.089,.023],[.182,.085,.015],[.189,.085,.008]]
  function pouch(row,t){
    const [y,w,bulge]=row,x=t*w
    const d=y<.066?.165:.156
    return [x,y+.008*t*t,-d*Math.sqrt(1-(x/.208)**2)-bulge*(1-.34*t*t)]
  }
  let previous
  for(const row of pocketRows){
    const next=range(21,k=>vertex(pouch(row,k/10-1),patch,.99-.14*Math.abs(k/10-1)**3))
    if(previous)join(previous,next,false)
    previous=next
  }
  for(const s of sides){
    const edge=pocketRows.map(r=>pouch(r,s))
    tube(rib,.006,edge)
    tube(stitch,.0017,pocketRows.map(r=>pouch(r,s*.94)))
    const meeting=edge.map(([x,y,z])=>[x*.98,y,z+.037])
    for(let i=1;i<edge.length;i++){
      const row=k=>[vertex(edge[k],rib),vertex(meeting[k],inside)]
      join(row(i-1),row(i),false,s<0)
    }
  }
  for(const row of [pocketRows[1],pocketRows.at(-1)]){
    tube(stitch,.0017,range(15,j=>pouch(row,j/7-1)),20)
  }

  // Lower hood drapes behind the shoulders; the rolled rim returns above
  // the collar and surrounds a recessed, darker lining.
  loft(fleece,[[.201,.03,.016,.135,0,.68],[.215,.074,.03,.147,.005,.8],
    [.25,.119,.048,.143],[.303,.15,.062,.14],[.341,.159,.071,.125],
    [.373,.156,.072,.112],[.399,.154,.073,.093],[.43,.14,.069,.081],
    [.461,.118,.062,.052],[.485,.092,.049,.031]],32,.9,(p,a)=>{
      p[1]+=.035*sin(a)**2+.007*sin(3*a)
      p[2]-=.011*cos(2*a+p[1]*24)
      return .94+.064*cos(2*a+p[1]*24)
    })
  tube(rib,.003,[[.003,.218,.177],[-.006,.25,.199],[-.003,.303,.209],
    [0,.347,.204],[.002,.399,.171],[0,.432,.147]])
  for(const s of sides){
    tube(patch,.0045,[[s*.018,.224,.17],[s*.07,.269,.193],
      [s*.12,.314,.187],[s*.148,.35,.165],[s*.149,.399,.128]])
  }
  loft(inside,[[.442,.098,.087,.013],[.474,.094,.082,.015],[.5,.084,.076,.019],
    [.513,.079,.073,.019]],32,.95,(p,a)=>{p[1]-=.06*Math.max(0,cos(a))**2},true)
  for(const s of sides){
    const rim=[[s*.002,.405,-.121],[s*.045,.431,-.11],[s*.077,.462,-.074],
      [s*.095,.483,-.025],[s*.101,.485,.043],[s*.082,.47,.089],
      [s*.041,.447,.128],[0,.442,.132]]
    tube(fleece,.0215,rim,28)
    tube(patch,.003,rim.map(([x,y,z])=>[x+s*.007,y+.012,z+(z>0?.015:-.014)]),24)
    oval(hardware,s*.043,.426,-.131,.010,.009,.004)
    oval(inside,s*.043,.426,-.135,.006,.0055,.003)
    const end=s<0?.224:.248
    tube(white,.0038,[[s*.043,.426,-.139],[s*.049,.395,-.143],[s*.047,.349,-.15],
      [s*.045,.294,-.159],[s*.052,end,-.161]],15)
    tube(hardware,.0042,[[s*.052,end+.003,-.161],[s*.053,end-.014,-.161]],1)
  }

  for(const s of sides){
    const tag=s<0?'L':'R'
    use('Upper'+tag)
    const sleeve=(p,a)=>wrinkles(p,a,.0025,.006)
    loft(fleece,[[.041,.035,.046,.005,-.031*s],[.031,.059,.074,.006,-.014*s],
      [.009,.077,.088,.005,.004*s],[-.023,.084,.095,.004,.014*s],
      [-.072,.087,.096,.002,.021*s],[-.13,.087,.094,0,.03*s],
      [-.181,.084,.092,.002,.035*s],[-.223,.082,.089,.004,.041*s],
      [-.241,.087,.098,.006,.044*s],[-.26,.081,.089,.006,.045*s,.91],
      [-.277,.086,.091,.003,.046*s],[-.304,.081,.084,.006,.048*s],
      [-.33,.068,.074,.006,.048*s],[-.351,.049,.052,.005,.048*s]],24,.93,sleeve)
    const shoulder=range(21,i=>{
      const a=tau*i/20,p=[s*(.021+.087*sin(a)),-.071-.014*sin(a),.002-.097*cos(a)]
      sleeve(p,a)
      return p
    })
    tube(rib,.0016,shoulder,30)
    use('Lower'+tag)
    loft(fleece,[[.052,.044,.051,.005],[.033,.065,.073,.006],
      [.009,.078,.082,.004,.002*s],[-.021,.081,.085,-.004,.006*s],
      [-.055,.078,.085,-.007,.009*s],[-.104,.071,.078,-.013,.009*s],
      [-.151,.068,.073,-.017,.006*s],[-.168,.063,.07,-.019,.004*s,.91],
      [-.182,.068,.073,-.019,s*.004],[-.199,.065,.067,-.018,.004*s],
      [-.213,.053,.059,-.018,.002*s,.86],[-.22,.047,.054,-.017]],24,.93,sleeve)
    loft(rib,[[-.259,.037,.039,-.019],[-.254,.041,.045,-.019],
      [-.237,.045,.049,-.019],[-.21,.049,.055,-.017]],36,.95,(p,a)=>{
        const wave=.0014*cos(18*a)
        p[0]+=wave*sin(a);p[2]-=wave*cos(a)
        return wave>0?1.065:.935
      })
    // Palm, individual curled fingers, then a separate thumb. Centres align
    // with the underside of the wrist even as the forearm rotates.
    loft(skin,[[-.224,.028,.03,-.019],[-.263,.029,.033,-.02,0,.84],
      [-.285,.032,.041,-.022,-s*.001],[-.313,.033,.046,-.023],
      [-.332,.027,.043,-.022],[-.34,.018,.035,-.022]],18,.9)
    for(let i=0;i<4;i++){
      const z=-.055+.0213*i,y=[-.396,-.407,-.402,-.388][i]
      const r=[.0115,.0118,.011,.0105][i]
      const finger=[[.006*s,-.318,z],[.01*s,-.349,z-.003],[-s*.001,y+.017,z+.001],[-s*.019,y,z+.004]]
      tube(skin,r,finger,9,.17)
      oval(skin,...finger[3],r*.85,r*.83,r*.84,10)
    }
    tube(skin,.015,[[s*.004,-.279,-.045],[s*.009,-.302,-.065],
      [-s*.001,-.331,-.074],[-s*.013,-.346,-.069]],10,.1)
    oval(skin,-s*.013,-.346,-.069,.014,.014,.013,10)

    use('Thigh'+tag)
    loft(cloth,[[.056,.047,.055,.005,-.005*s],[.012,.073,.084,.002,-.006*s],
      [-.059,.083,.093,.004,-.004*s],[-.124,.091,.102,.005],
      [-.208,.092,.104,-.004,.006*s],[-.293,.087,.093,-.009,.007*s],
      [-.345,.082,.086,-.009,.008*s],[-.373,.084,.088,-.012,.006*s],
      [-.391,.074,.083,-.01,.004*s,.92],[-.416,.078,.085,-.008,.002*s],
      [-.445,.075,.079,-.005],[-.47,.061,.067,-.004],[-.487,.035,.046,-.002]],
      24,.9,(p,a)=>wrinkles(p,a,.0025,.004))
    tube(navy,.0028,[[s*.047,-.086,-.076],[s*.07,-.114,-.06],
      [s*.085,-.16,-.043],[s*.093,-.19,-.029]])
    tube(flap,.0017,[[s*.061,-.093,-.066],[s*.076,-.122,-.053],
      [s*.09,-.16,-.036],[s*.096,-.191,-.027]])
    tube(navy,.002,[[-.058,-.113,.09],[0,-.115,.108],[.057,-.112,.09]])
    // Gusseted cargo pocket: rounded corners wrap around the outer thigh.
    const pouch=(p,a)=>{
      p[0]-=s*2.8*p[2]*p[2]
      p[1]+=.058*p[2]
      return .98+.05*sin(a*3)
    }
    loft(flap,[[-.321,.012,.054,-.008,.09*s,.83],[-.311,.02,.071,-.008,.092*s],
      [-.298,.021,.074,-.008,.093*s],[-.228,.021,.074,-.008,.094*s],
      [-.197,.016,.069,-.008,.093*s,.84]],20,.45,pouch)
    loft(cloth,[[-.243,.011,.066,-.008,s*.109],[-.236,.015,.074,-.008,s*.106],
      [-.203,.017,.076,-.008,s*.101],[-.194,.012,.071,-.008,s*.096]],20,.48,pouch)
    for(const z of [-.056,.036]){
      oval(navy,s*(.122-2.8*z*z),-.224+.058*z,z,.004,.008,.008)
    }
    tube(navy,.0023,[[s*.112,-.245,-.011],[s*.116,-.278,-.011],[s*.111,-.308,-.011]])
    tube(flap,.0026,[[s*.114,-.245,.001],[s*.116,-.278,.001],[s*.111,-.308,.001]])

    use('Shin'+tag)
    loft(cloth,[[.064,.051,.059,-.013],[.045,.066,.078,-.009],
      [.016,.073,.08,-.007],[0,.075,.083,-.001],[-.024,.074,.08,.003],
      [-.05,.07,.076,.006,0,.91],[-.079,.074,.083,.013,.005*s],
      [-.116,.074,.084,.014,.007*s],[-.192,.069,.078,.013,.007*s],
      [-.26,.06,.068,.01,.004*s],[-.308,.058,.064,.006,.002*s],
      [-.322,.064,.068,.006,.001*s],[-.34,.055,.062,.005,0,.91],
      [-.353,.058,.064,.006],[-.369,.053,.058,.006],[-.382,.045,.05,.005]],
      24,.94,(p,a)=>wrinkles(p,a,.0024,.006))
    tube(navy,.0018,[[s*.077,-.071,.008],[s*.081,-.14,.012],[s*.07,-.232,.004],[s*.059,-.314,.003]])
    loft(navy,[[-.399,.044,.047,0],[-.381,.049,.053,.002],[-.362,.049,.054,.001]],20,.91)
    loft(white,[[-.446,.043,.046],[-.392,.041,.045]],16)

    use('Shoe'+tag)
    // Gum sole and wrapped rubber foxing. The bottom of the outsole is
    // 93 mm below the ankle pivot, exactly tangent to the Walker plane.
    loft(stone,[[-.093,.056,.134,-.06],[-.088,.062,.144,-.06],[-.079,.064,.146,-.06]],24,.72)
    loft(sole,[[-.081,.064,.145,-.06],[-.075,.066,.148,-.06],
      [-.062,.066,.148,-.06],[-.048,.065,.149,-.06]],24,.75)
    loft(white,[[-.052,.064,.147,-.059],[-.039,.062,.145,-.059],
      [-.022,.061,.14,-.057],[-.006,.058,.12,-.041],[.014,.056,.095,-.02],
      [.036,.055,.074,-.001],[.069,.054,.069,.002],[.079,.05,.064,.003]],24,.82)
    loft(sole,[[.053,.054,.069,.002],[.066,.057,.071,.002],[.08,.054,.066,.003]],20,.85)
    loft(white,[[.073,.052,.064,.002],[.081,.055,.067,.002],[.087,.049,.06,.002]],20,.82)
    for(const q of sides){
      tube(sole,.004,[[q*.055,-.04,-.157],[q*.06,-.025,-.104],
        [q*.054,-.005,-.085],[q*.046,.021,-.068],[q*.04,.052,-.051]])
      tube(stone,.002,[[q*.058,-.046,-.129],[q*.064,-.032,-.049],[q*.061,-.026,.005],[q*.051,-.027,.046]])
      tube(sole,.003,[[q*.05,-.034,.044],[q*.06,.003,.004],[q*.049,.038,-.033]])
    }
    for(let i=0;i<7;i++){
      const y=-.009+i*.011,z=[-.159,-.138,-.119,-.101,-.087,-.077,-.069][i]
      tube(sole,.0037,[[-.032,y-.007,z+.01],[0,y+.003,z-.006],[.032,y-.003,z+.008]],6)
    }
    tube(navy,.005,[[-.012,-.021,.076],[0,.02,.075],[0,.056,.071],[0,.078,.07]],6)
    oval(flap,0,.013,.078,.016,.011,.002,10)
    for(let j=0;j<6;j++)tube(0xd4c5af,.0018,[[-.042,-.091,.034-.038*j],[.042,-.091,.034-.038*j]],1)
  }
  finish()
  return group
}
