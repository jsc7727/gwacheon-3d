// Local fitting study. Coordinates belong to the 13 unmodified pivots of
// Walker.glb, in metres. Each garment travels with the underlying joint.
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
  const cloth=0xe6e2d8,lining=0xbcb9ac,piping=0xcfcac0,denim=0x253548,navy=0x182637
  const skin=0xd89b76,lip=0xad6157,ink=0x161b20,metal=0x919898,cord=0x303940
  const pack=0x27323c,pocket=0x35424a,zip=0x101820,webbing=0x202930,accent=0xc77638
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
  use('Hips')
  panel(navy,[[-.067,.125,.084,.011],[-.04,.164,.112,.01],[.03,.17,.113,.012],[.114,.15,.095]],.86,.002)
  use('Spine')
  panel(cloth,[[-.068,.167,.122,.009],[-.054,.178,.128,.009],[-.031,.186,.134,.009],
    [.01,.189,.138,.009],[.025,.184,.133,.006],[.044,.187,.135,.006],
    [.094,.17,.118,.004],[.16,.168,.117],[.24,.185,.126,-.004],
    [.317,.207,.135,-.005],[.381,.218,.129,-.002],[.421,.218,.112],
    [.45,.197,.096],[.468,.152,.082],[.484,.095,.072],[.49,.062,.052]],.87,.0027)
  panel(piping,[[-.071,.166,.121,.009],[-.064,.174,.127,.009],[-.05,.178,.13,.009]],.86,.0018)
  panel(skin,[[.45,.065,.065],[.494,.06,.059,-.002],[.547,.055,.059,-.013],
    [.591,.055,.061,-.024]],1,0,1)
  // Folded storm hood and raised, open collar.
  panel(cloth,[[.315,.083,.051,.106],[.363,.132,.075,.106],[.409,.16,.083,.081],
    [.453,.146,.087,.055],[.48,.12,.07,.047],[.504,.089,.055,.04]],.88,.004)
  panel(lining,[[.454,.111,.089],[.49,.091,.083],[.508,.086,.079]],.88,.001)
  for(const s of halves){
    line(cloth,.016,[[s*.119,.429,.027],[s*.101,.467,-.037],[s*.073,.489,-.076],[s*.052,.467,-.102],[s*.015,.426,-.122]])
    line(lining,.0021,[[s*.157,.19,-.066],[s*.12,.125,-.1],[s*.076,.057,-.128]])
    line(piping,.0048,[[s*.156,.19,-.07],[s*.124,.127,-.101],[s*.08,.062,-.13]])
    line(piping,.0018,[[s*.193,.344,-.078],[s*.126,.313,-.118],[s*.048,.303,-.14],[s*.008,.305,-.143]])
  }
  const fastener=[[-.002,-.061,-.122],[0,-.019,-.132],[-.003,.023,-.13],
    [0,.105,-.117],[.002,.184,-.121],[-.001,.307,-.145],[0,.379,-.137],[0,.43,-.117]]
  line(0x787a73,.0031,fastener,1)
  for(const s of halves)line(piping,.0038,fastener.map(([x,y,z])=>[x+s*.006,y,z+.001]))
  box(metal,0,.418,-.124,.009,.018,.006,.002,0,2)
  line(cord,.002,[[0,.411,-.13],[.005,.391,-.138],[.01,.385,-.142]])
  // Shoulder webbing follows the chest, hooks over both shoulders and joins
  // the outer wings of the pack. Edge bindings stay on this same pivot.
  for(const s of halves){
    const strap=[[.156,.11,.131],[.18,.106,.047],[.174,.148,-.036],[.136,.223,-.09],
      [.118,.31,-.122],[.115,.384,-.119],[.119,.453,-.088],[.128,.48,-.038],
      [.13,.484,.021],[.122,.471,.085],[.107,.416,.127]].map(([x,y,z])=>[s*x,y,z])
    const points=[],faces=[]
    for(let j=0;j<strap.length;j++){
      const [x,y,z]=strap[j],w=j<3?.014:.025
      for(const a of [-1,1]){
        points.push(x+a*w,y,z)
        points.push(x+a*w,y+(j>=7&&j<=8?.013:0),z+(j<7?-.013:.011))
      }
      if(j)for(const [a,b] of [[0,1],[1,3],[3,2],[2,0]]){
        const u=(j-1)*4
        faces.push(u+a,u+a+4,u+b,u+b,u+a+4,u+b+4)
      }
    }
    mesh(webbing,points,faces)
    for(const a of [-1,1])line(0x465059,.002,strap.slice(3,10).map(([x,y,z],i)=>[x+a*.023,y+(i>3?.012:0),z+(i<4?-.013:.009)]))
    box(ink,s*.132,.246,-.118,.051,.036,.014,.005,-s*.15,1)
    box(0x646e73,s*.132,.247,-.126,.039,.006,.003,.001,-s*.15,2)
    line(webbing,.006,[[s*.13,.224,-.117],[s*.136,.182,-.113],[s*.145,.143,-.1]])
  }
  // Rounded ripstop commuter pack; gusset, piping, arched zipper, lid pull
  // tabs, quick access sleeve, two side pockets, carry loop and woven patch.
  panel(pack,[[.066,.099,.038,.158],[.077,.128,.064,.161],[.097,.145,.072,.165],
    [.174,.15,.08,.167],[.3,.148,.081,.161],[.386,.14,.078,.166],
    [.435,.128,.068,.163],[.465,.096,.047,.157],[.473,.053,.025,.151]],.55,.0015)
  panel(0x19242d,[[.06,.106,.046,.159],[.069,.128,.062,.163],[.085,.146,.077,.167],[.128,.151,.081,.168]],.55,.001)
  line(webbing,.010,[[-.054,.448,.139],[-.044,.5,.135],[0,.513,.135],[.044,.5,.135],[.054,.449,.139]])
  const arch=[[-.146,.181,.202],[-.146,.3,.204],[-.136,.397,.2],[-.1,.451,.194],[0,.467,.188],[.1,.451,.194],[.136,.397,.2],[.146,.3,.204],[.146,.181,.202]]
  line(zip,.0045,arch)
  line(0x59636b,.0014,arch.map(([x,y,z])=>[x,y-.007,z+.003]))
  for(const s of halves){
    box(0x344049,s*.142,.184,.162,.04,.137,.109,.017)
    box(ink,s*.145,.244,.162,.038,.014,.113,.006)
    box(0x161f27,s*.142,.315,.169,.025,.025,.137,.009)
    box(0x59636c,s*.161,.316,.17,.007,.032,.032,.003,0,1)
    line(ink,.005,[[s*.143,.116,.199],[s*.134,.103,.225],[s*.109,.096,.245]])
  }
  box(pocket,0,.202,.236,.267,.2,.05,.024)
  box(0x34414c,0,.293,.25,.245,.03,.02,.009)
  line(zip,.0031,[[-.108,.283,.261],[0,.28,.263],[.109,.282,.261]])
  line(0x515e67,.0016,[[-.108,.27,.261],[0,.267,.263],[.108,.269,.261]])
  box(metal,.093,.273,.265,.008,.021,.004,.002,.24,2)
  line(ink,.0019,[[.092,.272,.268],[.095,.239,.269],[.098,.233,.269],[.1,.248,.269]])
  for(const [x,y,z] of [[-.054,.464,.2],[-.069,.458,.203]]){
    box(metal,x,y,z,.012,.009,.009,.002,0,2)
    line(ink,.0023,[[x,y,.005+z],[x-.01,y-.029,z+.014],[x-.013,y-.051,z+.026]])
  }
  box(ink,0,.364,.244,.077,.03,.01,.004)
  box(0xacb9bb,0,.366,.25,.054,.0032,.002,.001)
  box(accent,-.106,.153,.263,.022,.034,.004,.002)
  box(0xedcf9e,-.106,.156,.266,.012,.005,.002,.0006)
  for(const s of halves){
    const side=s<0?'L':'R'
    use('Upper'+side)
    panel(cloth,[[.057,.036,.042,0,-s*.012],[.043,.057,.068,.004],[.018,.07,.081,.002,s*.011],
      [-.019,.076,.088,.003,s*.018],[-.075,.078,.086,.003,s*.025],
      [-.123,.074,.08,0,s*.032],[-.204,.067,.071,0,s*.04],
      [-.244,.065,.068,.005,s*.044],[-.259,.071,.074,.003,s*.048],
      [-.279,.063,.067,-.004,s*.049],[-.298,.068,.07,.003,s*.048],
      [-.316,.062,.064,.006,s*.048],[-.34,.052,.052,.006,s*.048]],.94,.0019)
    line(piping,.002,[[s*.048,.037,-.022],[s*.084,.004,-.005],[s*.1,-.075,-.001],[s*.11,-.213,.003],[s*.115,-.25,.006]])
    if(s<0)box(0xaaa99f,-.106,-.108,.001,.006,.043,.038,.002)
    use('Lower'+side)
    panel(cloth,[[.047,.043,.053,0,.001],[.02,.061,.065,.002,s*.003],[-.031,.069,.073,-.007,s*.006],
      [-.077,.063,.068,-.012,s*.009],[-.126,.06,.065,-.016,s*.009],
      [-.176,.052,.056,-.014,.005*s],[-.191,.058,.062,-.016,s*.004],[-.206,.052,.057,-.016],
      [-.229,.05,.052,-.015],[-.242,.041,.043,-.018]],.92,.0022)
    panel(lining,[[-.259,.038,.04,-.019],[-.255,.04,.043,-.019],[-.228,.044,.046,-.018]],.92,.001)
    line(piping,.002,[[s*.07,-.037,.008],[s*.068,-.111,.006],[s*.059,-.19,-.006],[s*.045,-.23,-.01]])
    // Palm, four curled fingers and an opposed thumb.
    egg(skin,-s*.003,-.294,-.022,.028,.061,.044)
    for(let j=0;j<4;j++){
      const z=-.049+.0185*j
      const L=[.393,.401,.395,.379][j]
      line(skin,.0103,[[0,-.315,z],[s*.002,-.35,z-.003],[-s*.007,-L+.018,z-.004],[-s*.019,-L+.005,z-.005]],1,.77)
      egg(skin,-s*.019,-L+.005,z-.005,.008,.009,.008)
    }
    line(skin,.013,[[s*.008,-.27,-.043],[s*.013,-.304,-.065],[s*.006,-.33,-.068]],1,.8)
    egg(skin,s*.005,-.33,-.067,.011,.013,.011)
    use('Thigh'+side)
    panel(denim,[[.064,.07,.076,0,-.008*s],[.018,.086,.106,.012],[-.057,.091,.113,.011],
      [-.132,.089,.104,.002],[-.217,.083,.094,-.008,.003*s],[-.305,.076,.087,-.009,s*.009],
      [-.345,.073,.082,-.012,s*.01],[-.374,.074,.084,-.012,s*.006],[-.389,.069,.081,-.015],
      [-.428,.069,.076,-.009],[-.458,.064,.067,.001],[-.476,.048,.052]],.9,.0025)
    line(navy,.0028,[[s*.089,-.05,.014],[s*.09,-.162,.008],[s*.085,-.24,.007],[s*.076,-.34,.01],[s*.071,-.415,.007]])
    box(0x293d52,s*.077,-.249,.003,.028,.128,.128,.013)
    box(navy,s*.087,-.198,.004,.018,.033,.132,.009)
    egg(0x465266,s*.098,-.201,.036,.003,.006,.006,0,2)
    use('Shin'+side)
    panel(denim,[[.052,.054,.061,-.015],[.016,.067,.077,-.007],[-.012,.065,.071,.004],
      [-.027,.068,.077,.011],[-.043,.064,.073,.002],[-.08,.069,.078,.012,s*.003],
      [-.151,.066,.076,.018,.008*s],[-.248,.056,.065,.013,.004*s],[-.311,.055,.061,.005],
      [-.336,.057,.066,.007],[-.357,.054,.062,.003],[-.375,.056,.064,.006],[-.391,.05,.057,.004]],.89,.0025)
    panel(navy,[[-.403,.05,.057,.003],[-.39,.051,.059,.005],[-.381,.053,.06,.005]],.89,.001)
    panel(0x999e9e,[[-.45,.044,.046],[-.371,.043,.048]])
    use('Shoe'+side)
    panel(0x343e48,[[-.093,.053,.131,-.06],[-.088,.059,.14,-.06],[-.078,.059,.142,-.06]],.72)
    panel(0xe5e5dc,[[-.08,.06,.143,-.06],[-.069,.061,.146,-.06],[-.054,.06,.144,-.06],[-.048,.057,.137,-.06]],.73)
    panel(0x8d9598,[[-.054,.058,.139,-.059],[-.04,.059,.139,-.057],[-.022,.054,.122,-.046],
      [-.009,.049,.086,-.017],[.015,.047,.074,-.011],[.041,.044,.059,.003]],.8)
    for(const q of halves){
      line(0xc8ceca,.005,[[q*.05,-.036,-.137],[q*.055,-.023,-.075],[q*.052,.006,-.048]])
      line(0x5c676d,.006,[[q*.053,-.037,-.09],[q*.055,-.027,-.016],[q*.04,.02,.042]])
    }
    for(let j=0;j<5;j++){
      const y=-.014+j*.008,z=-.128+j*.017
      line(0xe6e2d7,.0026,[[-.031,y-.006,z],[.001,y+.004,z-.003],[.031,y-.005,z+.004]])
    }
    box(0x61696a,0,-.016,.069,.056,.046,.014,.006)
    box(0xc4cbcc,0,-.005,.077,.042,.009,.003,.001)
  }

  use('Head')
  // A continuous jaw and skull, flatter at the cheeks than the back.
  panel(skin,[[-.005,.027,.033,-.055],[.003,.041,.049,-.045],[.016,.054,.068,-.031],
    [.04,.066,.084,-.014],[.066,.075,.092,-.008],[.083,.078,.094,-.005],
    [.098,.079,.093,-.003],[.111,.079,.092,-.002],[.125,.081,.099,-.001],
    [.147,.081,.1,.001],[.176,.075,.092,.004],[.203,.056,.074,.004],[.218,.027,.049,.004]],.87,0,1,
    (v,a,i)=>{if(i>=6&&i<=7&&Math.cos(a)>.55)v[2]+=.003*Math.sin(3*a)**2},48)
  for(const s of halves){
    egg(skin,s*.079,.082,.002,.0155,.031,.017,-s*.13)
    egg(0xad6b53,s*.09,.083,.001,.005,.019,.011)
    egg(skin,s*.09,.08,-.007,.0045,.012,.008)
    // Lids sit over a narrow sclera and deep brown irises.
    const eyeX=s*.032
    egg(0x945941,eyeX,.098,-.09,.018,.006,.004,s*.05)
    egg(0xe8d5be,eyeX,.097,-.092,.0145,.0046,.003,s*.05)
    egg(0x33231f,eyeX,.097,-.095,.005,.005,.002)
    egg(0x211915,eyeX,.098,-.096,.003,.0035,.0016)
    egg(0xffead1,eyeX-.0018,.0991,-.0977,.00085,.00085,.0005)
    line(0x412821,.0014,[[s*.016,.096,-.095],[s*.03,.102,-.096],[s*.04,.101,-.093],[s*.049,.098,-.087]],1,.28)
    line(0x302322,.0035,[[s*.014,.115,-.097],[s*.03,.118,-.095],[s*.044,.119,-.09],[s*.058,.114,-.078]],1,.31)
    egg(skin,s*.009,.067,-.103,.008,.006,.007)
    egg(0x86523f,s*.007,.064,-.108,.003,.0017,.002)
  }
  panel(skin,[[.061,.006,.007,-.103],[.069,.011,.012,-.104],[.078,.009,.01,-.102],
    [.102,.006,.007,-.096],[.124,.008,.005,-.094]],1,0,1)
  egg(lip,0,.039,-.098,.017,.0037,.003)
  line(0x854b42,.0017,[[-.021,.044,-.096],[0,.042,-.101],[.021,.044,-.096]],1,.75)
  // Dark, side-parted hair, sculpted nape and individual tapered locks.
  panel(0x161619,[[.043,.055,.069,.036],[.072,.077,.086,.022],[.122,.087,.102,.012],
    [.165,.089,.108,.003],[.19,.082,.101,.001],[.211,.066,.085,-.003],
    [.225,.044,.058,-.006],[.23,.019,.031,-.006]],.94,0,1,(v,a,i)=>{
      const front=Math.max(0,Math.cos(a))
      if(i<3)v[1]+=[.123,.095,.052][i]*front**.65
      if(i<2)v[1]+=.018*Math.sin(a)**2
      v[1]+=.0018*Math.sin(5*a);v[0]-=.006*i/7
    },56)
  for(let j=0;j<25;j++){
    const k=j/24,sign=j<16?-1:1,t=j<16?(16-j)/16:(j-15)/9
    const x=(k-.5)*.158
    const z=-.113+.043*Math.pow(2*k-1,2)
    line(j%4===0?0x252325:0x1e1e21,.0075,[
      [.012+x*.46,.21,-.045],[.016+x*.57,.204+.005*Math.cos(j),z+.028],
      [x+.014*sign,.172+.009*t,z+.004],[x+.008*sign,.144+.009*Math.sin(j*1.7),z-.002],
      [x,.127+.017*t+.005*Math.sin(j*2.34),z+.006]],1,.035)
  }
  for(let i=0;i<40;i++){
    const a=tau*(i/40)*.57+pi*.43,u=Math.sin(a),v=-Math.cos(a)
    line(i%3?0x1b1c21:0x282628,.0033,[[-.012+u*.043,.221,.054*v],[u*.079,.19,.096*v+.004],
      [u*.088,.151,.105*v+.01],[u*.083,.106,.096*v+.018],[u*.069,.056+.023*u*u+.005*Math.cos(i),.083*v+.024]],1,.16)
  }
  for(const [bone,pool] of buckets){
    for(const [kind,primitives] of pool){
      const combined=mergeGeometries(primitives)
      const part=new T.Mesh(combined,mats[kind])
      part.name='Realist_'+bone.name+'_'+kind
      part.castShadow=part.receiveShadow=true
      bone.add(part)
      for(const g of primitives)g.dispose()
    }
  }
  return group
}
