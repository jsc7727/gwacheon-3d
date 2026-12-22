// F — a soft, open knit and a canvas shoulder tote. All measurements are
// local to the existing Walker pivots. The unscaled rig faces negative Z.
import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

const {sin,cos,PI,abs}=Math
const tau=2*PI
const signed=(v,p)=>Math.sign(v)*abs(v)**p
const cloth=0xffcf70,light=0xffdc88,rib=0xeebe63,welt=0xdc9c43
const skin=0xf3bc94,white=0xfff6e9,ivory=0xf3e4d3
const denim=0x91a8c7,washed=0xa1b7d1,indigo=0x61778f,thread=0xd4b38b
const lilac=0xccadd7,fold=0xac87be,selvedge=0xe0c6e4

// A tiny repeated weave. Three's mipmaps average back to the fabric tint
// once the yarn is smaller than one screen pixel.
function textile(twill){
  const n=96,rgba=new Uint8Array(n*n*4)
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){
    const p=i*tau/6,q=j*tau/8
    const fibres=twill?cos(p+q)*12+cos(2*p-q)*6:cos(p+1.3*sin(q))*11+sin(2*q)*5
    const light=Math.round(229+fibres+6*sin(3*p+2*q))
    rgba.set([light,light,light,255],(j*n+i)*4)
  }
  const texture=new T.DataTexture(rgba,n,n)
  texture.wrapS=texture.wrapT=T.RepeatWrapping
  texture.generateMipmaps=true
  texture.minFilter=T.LinearMipmapLinearFilter
  texture.magFilter=T.LinearFilter
  texture.needsUpdate=true
  return texture
}

export function outfit(group,physical=false){
  const pools=new Map()
  const twill=textile(true),knit=textile(false)
  const mats=[knit,twill,null,null].map((map,i)=>new T.MeshStandardMaterial({
    vertexColors:true,map,roughness:[.92,.85,.69,.43][i],side:i<2?T.DoubleSide:T.FrontSide
  }))
  let sets
  function on(name,wear){
    const key=physical?name+'_'+wear:name
    if(!pools.has(key)){
      const parent=group.getObjectByName(name)
      if(!parent)throw Error('Missing Walker joint '+name)
      pools.set(key,{parent,wear,sets:mats.map(()=>[])})
    }
    sets=pools.get(key).sets
  }
  function keep(g,tint,kind){
    const count=g.attributes.position.count,c=new T.Color(tint)
    const colors=new Float32Array(count*3)
    for(let i=0;i<count;i++){
      colors[3*i]=c.r
      colors[3*i+1]=c.g
      colors[3*i+2]=c.b
    }
    g.setAttribute('color',new T.BufferAttribute(colors,3))
    sets[kind].push(g)
  }
  function egg(tint,x,y,z,w,h,d,kind=2,angle=0){
    keep(new T.SphereGeometry(1,14,10).scale(w,h,d).rotateZ(angle).translate(x,y,z),tint,kind)
  }
  function seam(tint,r,nodes,kind=2){
    const path=new T.CatmullRomCurve3(nodes.map(p=>new T.Vector3(...p)))
    keep(new T.TubeGeometry(path,Math.max(3,2*nodes.length),r,6,false),tint,kind)
  }
  // Indexed fabric surface, sharing normals across the back seam. U follows
  // the circumference and V follows the physical height, not the ring index.
  function fabric(tint,kind,rows,cols,point,repeat=8,closed=true){
    const xyz=[],uv=[],indices=[]
    for(let i=0;i<rows;i++)for(let j=0;j<=cols;j++){
      const u=j/cols,p=point(i,u)
      xyz.push(...p);uv.push(u*repeat,p[1]*10)
      if(i&&j){
        const d=xyz.length/3-1,a=d-cols-2
        indices.push(a,d-1,a+1,a+1,d-1,d)
      }
    }
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
    g.setIndex(indices)
    g.computeVertexNormals()
    if(closed){
      const v=new T.Vector3(),w=new T.Vector3(),n=g.attributes.normal
      for(let a=0;a<n.count;a+=cols+1){
        v.fromBufferAttribute(n,a).add(w.fromBufferAttribute(n,a+cols)).normalize()
        n.setXYZ(a,v.x,v.y,v.z);n.setXYZ(a+cols,v.x,v.y,v.z)
      }
    }
    keep(g,tint,kind)
  }
  function sweep(tint,kind,rows,folds=0,power=1,n=24,detail=null){
    const width=Math.max(...rows.map(r=>r[1]))
    function at(i,u){
      const [y,w,d,z=0,x=0]=rows[i],a=tau*u
      const q=folds*(.64*sin(7*a+y*9)+.34*sin(11*a-y*17)+.22*sin(4*a+27*y))
      const pt=[x+(w+q)*signed(sin(a),power),y,z-(d+q)*signed(cos(a),power)]
      if(detail)detail(pt,a,i)
      return pt
    }
    fabric(tint,kind,rows.length,n,at,width*tau*10)
    return at
  }
  function lineOn(tint,r,rows,fn){
    seam(tint,r,rows.map(fn))
  }
  const sides=[[-1,'L'],[1,'R']]
  on('Hips','pants')
  // High waist, narrow yoke, belt loops and a recessed fly.
  const hipRows=[[-.079,.088,.077,.004],[-.054,.159,.117,.012],[-.004,.176,.13,.012],
    [.057,.175,.124,.006],[.12,.157,.107],[.162,.146,.10],[.173,.143,.098]]
  sweep(denim,1,hipRows,.0016,.91,32)
  const waist=sweep(indigo,1,[[.119,.158,.109],[.124,.162,.112],[.162,.15,.105],[.167,.145,.101]],0,.91,36)
  sweep(denim,1,[[.124,.163,.113],[.16,.152,.106],[.164,.149,.106]],0,.92,36)
  for(const i of [1,2])lineOn(thread,.00135,Array.from({length:17},(_,j)=>j),j=>{
    const [x,y,z]=waist(i,(j-8)/32);return [x,y,z-.002]
  })
  seam(indigo,.003,[[.006,.164,-.107],[.008,.119,-.11],[.008,.056,-.122],[.009,-.015,-.122],[0,-.061,-.101]])
  seam(thread,.0014,[[.025,.118,-.109],[.026,.064,-.118],[.022,.005,-.123],[.01,-.019,-.122]])
  egg(0xd49b55,.003,.144,-.111,.011,.011,.004,3)
  for(const [s] of sides){
    seam(indigo,.009,[[s*.076,.111,-.099],[s*.071,.136,-.101],[s*.067,.167,-.096]])
    seam(washed,.006,[[s*.076,.111,-.105],[s*.071,.136,-.107],[s*.067,.167,-.102]])
    seam(thread,.0016,[[s*.095,.113,-.088],[s*.121,.061,-.087],[s*.169,.023,-.049]])
  }

  on('Spine','inner')
  // White tucked tee and ribbed crew neck.
  sweep(white,0,[[.108,.135,.098],[.126,.15,.111,-.005],[.14,.156,.114,-.004],
    [.159,.148,.103,-.008],[.177,.144,.111,-.009],[.221,.145,.108,-.006],
    [.275,.166,.12,-.012],[.321,.171,.121,-.013],[.371,.163,.11,-.011],
    [.41,.154,.103,-.006],[.438,.12,.087,-.005],[.46,.082,.066,-.012]],.003,.97,40,
    (p,a,i)=>{if(i>=9)p[1]-=(i-8)*.011*Math.max(0,cos(a))})
  sweep(ivory,0,[[.452,.091,.079,-.01],[.458,.092,.079,-.01],
    [.469,.079,.072,-.01],[.471,.066,.063,-.011],[.463,.049,.047,-.011]],0,1,36,
    (p,a)=>{p[1]-=.032*Math.max(0,cos(a))})
  on('Spine','top')
  // Open cardigan, asymmetric hem drape. The button bands are curved
  // extensions of the same surface and remain attached at every fold.
  const rows=[
    [-.074,.211,.166,.009,.108],[-.066,.212,.168,.009,.107],[-.042,.212,.167,.008,.103],
    [-.032,.212,.167,.008,.101],[-.022,.217,.172,.008,.099],[.012,.211,.164,.007,.095],
    [.047,.199,.15,.003,.088],[.107,.182,.135,.001,.076],[.161,.178,.134,0,.065],
    [.212,.181,.132,-.003,.062],[.264,.191,.143,-.008,.065],[.315,.2,.146,-.008,.07],
    [.36,.209,.143,-.006,.076],[.404,.213,.13,-.002,.083],[.431,.202,.121,0,.089],
    [.45,.185,.112,.002,.091],[.466,.154,.092,.004,.09],[.478,.116,.081,.001,.077],
    [.483,.082,.074,0,.053]]
  function jacket(i,u,raise=0){
    const [y,w,d,z,gap]=rows[i],alpha=Math.asin(gap/w)
    const a=alpha+(tau-2*alpha)*u,back=cos(a),side=sin(a)
    const f=.0032*sin(8*a+y*10)+.0021*cos(a*13-y*17)+.002*sin(a*5+25*y)
    const slack=i<4?.35:i>14?.34:1
    return [(w+slack*f+raise)*side,y-(i<7?(7-i)*.0024*side:0)+.002*sin(a*4),
      z-(d+slack*f+raise)*signed(back,i<5?.80:1)]
  }
  fabric(cloth,0,rows.length,54,jacket,11,false)
  fabric(rib,0,4,100,(i,u)=>jacket(i,u,.0018+.0015*cos(u*tau*50)),12,false)
  fabric(light,0,2,48,(i,u)=>jacket(i?3:2,u,.003),10,false)
  for(const [s] of sides){
    function band(i,t){
      const [x,y,z]=jacket(i,s>0?0:1)
      return [x+s*t*.031,y,z-.006+.02*t*t]
    }
    fabric(light,0,rows.length,6,(i,u)=>band(i,(s>0?u:1-u)),.32,false)
    for(const f of [.03,.92])lineOn(rib,.00185,rows.map((_,i)=>i),i=>band(i,f))
    for(const i of [2,7,9,11]){
      const [x,y,z]=band(i,.45)
      if(s<0){
        egg(welt,x,y,z-.008,.0135,.0135,.006,3)
        egg(light,x,y,z-.011,.0105,.0105,.005,3)
        for(const d of [-.003,.003])egg(0xa27032,x+d,y,z-.016,.0016,.002,.001)
      }else seam(0xaf7b36,.0023,[[x,y-.01,z-.006],[x,y+.01,z-.006]])
    }
  }
  // Sleeve cuffs gather above the wrist. Small alternating radius changes
  // soften the elbow without moving any of the joint centres.
  for(const [s,tag] of sides){
    on('Upper'+tag,'sleeve')
    sweep(cloth,0,[[-.352,.034,.04,.006,s*.047],[-.314,.07,.081,.004,s*.048],
      [-.278,.083,.086,.003,s*.045],[-.25,.079,.085,.007,s*.045],
      [-.229,.082,.087,.007,s*.044],[-.162,.078,.09,.004,s*.037],
      [-.104,.076,.085,.003,s*.03],[-.054,.075,.096,.005,s*.021],
      [-.002,.07,.097,.003,s*.002],[.026,.062,.086,.004,-s*.009],
      [.044,.048,.063,.001,-s*.023],[.053,.018,.026,.004,-s*.038]],.0025,1,28)
    sweep(rib,0,[[-.089,.077,.089,.004,s*.026],[-.084,.078,.089,.004,s*.026]],0,1,28,
      (p,a)=>{p[1]+=.027*s*sin(a)})
    on('Lower'+tag,'sleeve')
    sweep(cloth,0,[[-.239,.044,.051,-.01],[-.22,.061,.064,-.008],
      [-.196,.077,.078,-.006],[-.169,.067,.067,-.006],[-.156,.075,.077,-.003],
      [-.115,.08,.079,-.004],[-.043,.082,.085,.002],[.001,.076,.083,.002],
      [.032,.068,.076],[.065,.04,.037]],.004,.99,30,
      (p,a,i)=>{if(i>0&&i<6)p[1]+=.008*sin(a*2+i*.62)})
    sweep(rib,0,[[-.276,.037,.042,-.01],[-.272,.047,.051,-.01],[-.22,.055,.059,-.008],
      [-.207,.054,.057,-.008]],0,1,64,(p,a)=>{p[0]+=.00155*cos(32*a)*sin(a);p[2]-=.00155*cos(32*a)*cos(a)})
    on('Lower'+tag,'skin')
    // Rounded wrist, metacarpal pad, individual tapered fingers and thumb.
    const grip=s>0
    sweep(skin,2,[[-.351,.018,.029,-.005,-s*.005],[-.329,.024,.039,-.007,-s*.005],
      [-.308,.024,.038,-.011,-s*.003],[-.285,.022,.028,-.012],[-.268,.024,.029,-.011],[-.24,.026,.029,-.01]],0,.89,18)
    for(let i=0;i<4;i++){
      const z=-.035+i*.018
      const y=[-.387,-.394,-.388,-.373][i]+(grip?.021:0)
      const cx=grip?-.04:.017
      seam(skin,.0092,[[-s*.004,-.328,z],[-s*.005,-.346,z],
        [grip?-.013:.009,y+.002,z+.005],[cx,y+(grip?.018:0),z+.005]])
      egg(skin,cx,y+(grip?.018:0),z+.005,.009,.009,.009)
    }
    seam(skin,.012,[[-s*.003,-.299,-.029],[-s*.017,-.318,-.051],[-s*.025,-.337,-.047]])
    egg(skin,-s*.025,-.337,-.047,.012,.011,.011)

    // Loose washed jeans. Seam lines follow the outside of each section,
    // including the diagonal creases at the knee and the break over the shoe.
    function jeans(rows,lower){
      const at=sweep(denim,1,rows,.0018,.91,32,(v,a,i)=>{
        const k=lower?sin(PI*i/(rows.length-1)):Math.max(0,1-i/7)
        const turn=sin(2*a+.6*s)
        v[1]+=.014*k*turn
        v[0]+=.003*k*sin(a+i)
        v[2]+=.004*k*cos(a*3+i*.75)
      })
      for(const band of [-1,0,1]){
        const u=(s>0?.25:.75)+band*.012
        lineOn(band===0?indigo:thread,band===0?.00155:.00088,rows.map((_,i)=>i),i=>{
          const [x,y,z]=at(i,u)
          return [x+s*.0013,y,z]
        })
      }
    }
    on('Thigh'+tag,'pants')
    jeans([[-.486,.058,.061,-.006],[-.459,.077,.086,-.007],[-.429,.086,.094,-.008],
      [-.404,.087,.097,-.009],[-.38,.084,.092,-.003],[-.344,.089,.094,-.006],
      [-.285,.087,.102],[-.197,.091,.108,.008],[-.109,.091,.111,.006],
      [-.055,.084,.102,.004],[.014,.077,.091,.003],[.047,.065,.08,.003]],false)
    // Pocket welts follow the trouser envelope below the moving hem.
    // Do not attach a projecting flat patch to a rotating thigh.
    for(const t of [0,.004]){
      const nodes=[[-.048,-.078],[-.048,-.12],[-.042,-.145],[0,-.165],
        [.042,-.145],[.048,-.12],[.048,-.078]]
      seam(thread,.001,nodes.map(([x,y])=>[x*s,y+t,
        .008+.113*Math.sqrt(1-(x/.096)**2)-Math.max(0,y+.109)*.26]))
    }
    on('Shin'+tag,'pants')
    jeans([[-.382,.089,.104,.001],[-.369,.093,.107,.001],[-.348,.089,.102,.004],
      [-.322,.094,.108,.01],[-.28,.093,.098,.012],
      [-.191,.089,.099,.013],[-.143,.087,.096,.013],[-.099,.089,.096,.01],
      [-.067,.083,.091,.004],[-.049,.089,.098,-.004],[-.026,.085,.094,-.002],
      [.005,.084,.091,-.004],[.038,.074,.078,-.002]],true)
    // Separate thick folded ankle hem and inner return. Keep the sole clear.
    const hem=sweep(washed,1,[[-.408,.089,.106,.001],[-.404,.095,.112,.001],
      [-.388,.096,.112,.001],[-.375,.095,.11,.001]],0,.9,36,(p,a,i)=>{p[1]+=.017*Math.max(0,cos(a))*(1-i/3)})
    for(const level of [1,2])lineOn(thread,.00118,Array.from({length:33},(_,j)=>j),i=>hem(level,i/32))
    sweep(indigo,1,[[-.408,.089,.106,.001],[-.383,.054,.066],[-.345,.049,.06]],0,.9,36,
      (p,a,i)=>{if(!i)p[1]+=.017*Math.max(0,cos(a))})
    on('Shin'+tag,'socks')
    sweep(ivory,2,[[-.453,.041,.048],[-.421,.046,.055],[-.346,.046,.053]])

    on('Shoe'+tag,'shoes')
    // Ivory court sneakers with contrasting rubber outsole and lace stays.
    sweep(0xc5a88e,2,[[-.093,.002,.002,-.054],[-.093,.059,.144,-.054],
      [-.089,.066,.154,-.054],[-.082,.07,.155,-.054]],0,.76,32)
    sweep(ivory,2,[[-.084,.069,.154,-.054],[-.076,.073,.156,-.055],
      [-.052,.073,.156,-.055],[-.043,.07,.153,-.055]],0,.76,32)
    const vamp=sweep(white,2,[[-.046,.071,.155,-.054],[-.031,.069,.15,-.053],
      [-.018,.065,.142,-.05],[-.008,.061,.129,-.039],[.001,.059,.096,-.02],
      [.022,.056,.076,-.001],[.039,.05,.062,-.001]],0,.83,32)
    lineOn(0xd9c3aa,.0014,Array.from({length:17},(_,i)=>i),i=>vamp(1,(i-8)/32))
    for(const side of [-1,1])seam(ivory,.005,[[side*.048,-.024,-.147],[side*.05,-.005,-.111],[side*.04,.024,-.056]])
    for(let j=0;j<4;j++){
      const z=-.142+j*.022,y=-.004+j*.009
      seam(0xfffdf5,.0039,[[-.039,y-.009,z],[0,y,z+.002],[.04,y-.008,z+.01]])
    }
    for(let j=0;j<7;j++)seam(0xc6ab92,.0018,[[-.045,-.091,-.15+j*.032],[0,-.091,-.14+j*.032],[.045,-.091,-.15+j*.032]])
  }

  on('Spine','bag')
  // Open lavender canvas tote. The elliptical sweep is tilted away from
  // the hip, with a boxed bottom, folded upper edge and slack side panel.
  const sections=[
    [-.217,.055,.091,.061,.272],[-.207,.077,.125,.055,.275],
    [-.19,.083,.131,.05,.274],[-.166,.081,.134,.046,.267],
    [-.088,.079,.132,.038,.252],[-.009,.072,.126,.025,.238],
    [.05,.064,.122,.018,.228],[.083,.06,.119,.012,.221],
    [.104,.058,.115,.011,.217]]
  function canvasPoint(i,u){
    const [y,w,d,z,x]=sections[i],a=tau*u
    const pleat=.006*sin(a*5+y*3)+.004*cos(8*a-4*y)+.002*sin(a*12+y*2)
    return [x+(w+pleat)*signed(sin(a),.71),y+.009*sin(3*a-y*2)-.013*sin(a),
      z-(d+pleat)*signed(cos(a),.78)]
  }
  fabric(lilac,0,sections.length,40,canvasPoint,7)
  fabric(fold,0,2,40,(i,u)=>{
    const p=canvasPoint(8,u)
    if(!i){p[1]-=.054;p[0]-=.009*sin(tau*u);p[2]+=.012*cos(tau*u)}
    return p
  },7)
  fabric(lilac,0,2,40,(i,u)=>{
    const p=canvasPoint(0,u)
    return i?p:[.273+.001*sin(u*tau),-.22,.061-.001*cos(u*tau)]
  },7)
  for(const u of [.107,.415,.647])lineOn(fold,.0016,sections.map((_,i)=>i),i=>canvasPoint(i,u))
  for(const i of [1,7,8])lineOn(i===8?selvedge:fold,.00145,Array.from({length:41},(_,j)=>j),j=>canvasPoint(i,j/40))
  on('Spine','strap')
  const strap=[[.218,.064,-.111],[.199,.132,-.123],[.168,.212,-.132],
    [.138,.29,-.15],[.125,.342,-.151],[.119,.397,-.132],[.122,.449,-.086],
    [.126,.476,-.013],[.138,.45,.083],[.151,.377,.133],[.165,.273,.152],
    [.183,.187,.158],[.207,.101,.135],[.215,.062,.134]]
  const path=new T.CatmullRomCurve3(strap.map(p=>new T.Vector3(...p)))
  function handle(i,u){
    const p=path.getPointAt(i/48),t=path.getTangentAt(i/48)
    const w=(u-.5)*.038
    return [p.x+w,p.y-w*t.x*t.y,p.z-w*t.x*t.z]
  }
  fabric(lilac,0,49,4,handle,.36,false)
  for(const k of [.04,.96])lineOn(selvedge,.0016,Array.from({length:25},(_,i)=>i),j=>handle(2*j,k))
  on('Spine','bag')
  // Folded strap anchors on the front and back panels.
  for(const z of [-.11,.136]){
    lineOn(lilac,.003,[-1,1],s=>[.215+s*.018,.064,z])
    seam(selvedge,.001,[[.197,.064,z],[.234,.094,z]])
    seam(selvedge,.001,[[.197,.094,z],[.234,.064,z]])
  }
  for(const {parent,wear,sets} of pools.values()){
    for(const [i,parts] of sets.entries()){
      if(!parts.length)continue
      const geometry=mergeGeometries(parts)
      const mesh=new T.Mesh(geometry,mats[i])
      mesh.name='Cardigan_'+parent.name+'_'+i+(physical?'_'+wear:'')
      if(physical)mesh.userData.wear=wear
      mesh.castShadow=mesh.receiveShadow=true
      parent.add(mesh)
      for(const p of parts)p.dispose()
    }
  }
  return group
}

// Optional right-hand grip, applied only by a pose controller. Static outfit
// creation never changes the host's joint hierarchy or default transforms.
export function holdStrap(group){
  const upper=group.getObjectByName('UpperR'),lower=group.getObjectByName('LowerR')
  // Constrain the palm to the strap, preserving the upper arm length.
  const grip=new T.Vector3(.125,.342,-.158).sub(upper.position)
  const palm=new T.Vector3(0,-.321,-.013)
  const axis=grip.clone().normalize()
  const along=(lower.position.lengthSq()-palm.lengthSq()+grip.lengthSq())/(2*grip.length())
  const elbow=new T.Vector3(.078,-.275,-.064)
  elbow.addScaledVector(axis,-elbow.dot(axis))
    .setLength(Math.sqrt(lower.position.lengthSq()-along*along)).addScaledVector(axis,along)
  upper.quaternion.setFromUnitVectors(lower.position.clone().normalize(),elbow.clone().normalize())
  lower.quaternion.setFromUnitVectors(palm.normalize(),grip.sub(elbow).normalize())
    .premultiply(upper.quaternion.clone().invert())
}
