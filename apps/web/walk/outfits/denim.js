// Outfit E. Local Y up, -Z forward, 1 m per unit. All panels live on the
// existing Walker pivot hierarchy. Head, neck and visibility belong to caller.
import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

let twill
function weave(){
  if(twill)return twill
  const n=128,pix=new Uint8Array(n*n*4)
  let seed=89
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0
    const v=Math.round(176+seed/4294967296*60+16*Math.cos(Math.PI*(x+2*y)/2))
    pix.set([v,v,v,255],4*(x+y*n))
  }
  twill=new T.DataTexture(pix,n,n,T.RGBAFormat)
  twill.wrapS=twill.wrapT=T.RepeatWrapping
  twill.magFilter=T.LinearFilter
  twill.minFilter=T.LinearMipmapLinearFilter
  twill.generateMipmaps=true
  twill.anisotropy=4
  twill.needsUpdate=true
  return twill
}

export function outfit(group,physical=false){
  const denim=0x8198bf,washed=0x92a6c6,facing=0x9eacc6,indigo=0x60799d
  const sand=0xd3c4af,thread=0xad9a87,skin=0xf3bc94
  const cotton=0xfff9ee,sole=0xe6dfd2,suede=0xece8e0
  const canvas=0x302d30,straps=0x252328,trim=0x141419,clip=0x48444a
  const jeans=0x49454a,hem=0x544e50,welt=0x383437
  const signs=[-1,1],pi=Math.PI,tau=pi*2,sin=Math.sin,cos=Math.cos
  const materials=[
    new T.MeshStandardMaterial({map:weave(),vertexColors:true,roughness:.86,side:T.DoubleSide}),
    new T.MeshStandardMaterial({vertexColors:true,roughness:.67,side:T.DoubleSide}),
    new T.MeshStandardMaterial({vertexColors:true,roughness:.4,metalness:.33})
  ]
  const batches=new Map()
  let parts
  function use(name,wear){
    const key=physical?name+'_'+wear:name
    if(!batches.has(key)){
      const bone=group.getObjectByName(name)
      if(!bone)throw Error('Missing Walker bone '+name)
      batches.set(key,{bone,wear,sets:materials.map(()=>[])})
    }
    parts=batches.get(key).sets
  }
  function put(g,tint,m=0){
    if(!g.index){const n=g.attributes.position.count;g.setIndex(Array.from({length:n},(_,i)=>i))}
    if(!g.attributes.normal)g.computeVertexNormals()
    const p=g.attributes.position
    const colour=new T.Color(tint).multiplyScalar(m===0?1.19:1)
    const rgb=new Float32Array(p.count*3),uv=new Float32Array(p.count*2)
    for(let i=0;i<p.count;i++){
      const x=p.getX(i),y=p.getY(i),z=p.getZ(i)
      const k=m===0?1+.03*sin(63*x+28*z+18*y)*cos(46*y-19*z):1
      rgb.set([colour.r*k,colour.g*k,colour.b*k],3*i)
      uv[2*i]=(x+.79*z)/.28;uv[2*i+1]=(y+.15*x-.27*z)/.28
    }
    g.setAttribute('color',new T.BufferAttribute(rgb,3))
    g.setAttribute('uv',new T.BufferAttribute(uv,2))
    parts[m].push(g)
  }
  function oval(c,x,y,z,w,h,d,m=1,rz=0){
    put(new T.SphereGeometry(1,12,8).scale(w,h,d).rotateZ(rz).translate(x,y,z),c,m)
  }
  function box(c,x,y,z,w,h,d,r=.003,rz=0,m=1){
    put(new RoundedBoxGeometry(w,h,d,1,r).rotateZ(rz).translate(x,y,z),c,m)
  }
  function line(c,r,points,m=1,steps=points.length===2?1:points.length*2){
    const curve=new T.CatmullRomCurve3(points.map(v=>new T.Vector3(...v)))
    put(new T.TubeGeometry(curve,steps,r,5,false),c,m)
  }
  function patch(c,pts,faces,m=0){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(pts.flat(),3))
    g.setIndex(faces)
    put(g,c,m)
  }
  // Curved panels generated as a stack of transverse slices. Choose the
  // winding explicitly so that both mirrored panels are lit identically.
  function grid(c,rows,m=0,mirror=false,closed=false){
    const n=rows[0].length,faces=[]
    for(let i=0;i<rows.length-1;i++)for(let j=0;j<n-(closed?0:1);j++){
      const a=i*n+j,b=i*n+(j+1)%n
      faces.push(a,a+n,b,b,a+n,b+n)
    }
    patch(c,rows.flat(),mirror?faces.reverse():faces,m)
  }
  const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i))
  function loft(c,rows,power=.92,fold=null,n=24,m=0){
    const pow=t=>Math.sign(t)*Math.abs(t)**power
    const slices=rows.slice().sort((a,b)=>a[0]-b[0]).map(([y,w,d,z=0,x=0],i)=>
      seq(n,j=>{
        const a=2*pi*j/n
        const p=[x+w*pow(sin(a)),y,z-d*pow(cos(a))]
        if(fold)fold(p,a,i)
        return p
      }))
    grid(c,slices,m,false,true)
    for(const k of [0,1]){
      const ix=[]
      for(let j=1;j<n-1;j++)ix.push(0,j+k,j+1-k)
      patch(c,slices[k?slices.length-1:0],ix,m)
    }
  }
  const fabric=(amp,wave)=>(p,a)=>{
    const ripple=amp*(sin(6*a+p[1]*12)+.45*sin(11*a-p[1]*32))
    p[0]+=ripple*sin(a);p[2]-=ripple*cos(a)
    p[1]+=wave*(sin(2*a+9*p[1])+.34*cos(5*a-16*p[1]))
  }
  function button(x,y,z,r=.007){
    oval(0x596d91,x,y,z,r*1.12,r*1.12,.003)
    oval(0xf5ead8,x,y,z-.002,r,r,.0035,2)
    for(const s of signs)oval(0xa58f79,x+s*r*.27,y,z-.0055,.00085,.001,.00045)
  }

  use('Hips','pants')
  loft(jeans,[[-.118,.063,.067,.003],[-.09,.119,.076,.003],[-.05,.15,.09,.004],
    [.02,.156,.095,.004],[.069,.14,.082,.005],[.102,.13,.08]],.82,fabric(.0014,.002))

  use('Spine','inner')
  // The cotton undershirt runs up underneath the open denim layer.
  loft(cotton,[[-.087,.154,.135],[-.076,.159,.137],[-.028,.159,.131],
    [.034,.16,.125],[.059,.155,.115],[.093,.158,.116],
    [.169,.147,.112],[.263,.16,.117,-.003],[.336,.181,.122,-.005],
    [.39,.19,.113,-.002],[.427,.18,.096],[.45,.14,.08],[.468,.078,.063]],
    .92,(p,a,i)=>{
      const t=Math.max(0,1-i/6)
      p[1]+=t*(-p[0]*.16-.009*sin(4*a))+Math.sin(p[1]*44+2*a)*.003
      if(i>=11)p[1]-=.026*Math.max(0,cos(a))**2
      p[2]-=.0025*sin(a*5+p[1]*32)
    })
  const neck=(p,a)=>{p[1]-=.026*Math.max(0,cos(a))**2}
  loft(0xece6db,[[.449,.104,.087],[.454,.098,.084],[.47,.078,.066]],.95,neck)
  loft(cotton,[[.454,.101,.085],[.465,.092,.079],[.471,.078,.066]],.95,neck)
  use('Spine','top')
  // One continuous half-pattern for each side, front opening to back seam.
  // The shorter hem on the pocket side rises over the hip.
  const pattern=[
    [-.114,.208,.172,.087],[-.105,.207,.171,.086],[-.087,.204,.166,.082],
    [-.048,.197,.16,.073],[-.009,.19,.151,.067],[.023,.186,.144,.063],
    [.051,.183,.142,.061],[.081,.178,.134,.058],[.143,.176,.13,.055],
    [.217,.185,.133,.049],[.286,.195,.138,.047],[.341,.207,.141,.046],
    [.384,.214,.133,.044],[.411,.213,.12,.044],[.433,.198,.106,.042],
    [.451,.159,.091,.044],[.46,.123,.082,.047],[.47,.076,.068,.051]
  ]
  for(const s of signs){
    function sample(row,u,raise=0){
      const [y,rx,rz,opening]=row
      const a0=Math.asin(opening/rx),a=a0+(pi-a0)*u
      const ease=Math.max(0,1-(y+.15)/.34)
      const pinch=s<0?ease*Math.max(0,cos(a)):0
      const wave=(.002+.004*ease)*sin(7*a+9*y)*sin(a)+.002*cos(12*a-22*y)
      const depth=wave+.009*pinch*sin(y*73+5*a)
      const x=s*((rx+depth+raise)*sin(a)+.009*pinch)
      const v=y+.013*ease*sin(a*2.4)+.05*pinch+.005*sin(3*a-14*y)*sin(a)
      return [x,v,.006-(rz+depth+raise)*cos(a)-.031*Math.exp(-9*u)]
    }
    grid(denim,pattern.map(r=>seq(31,j=>sample(r,j/30))),0,s<0)
    grid(washed,pattern.map(r=>seq(4,j=>sample(r,j*.019,.002))),0,s<0)
    for(const t of [.005,.049,.057])line(t===.057?indigo:sand,.0011,pattern.map(r=>sample(r,t,.0035)))
    line(sand,.0011,seq(21,j=>sample(pattern[1],j/20,.002)))
    line(indigo,.0022,seq(21,j=>sample(pattern[0],j/20,.001)))
    for(const i of [2,4,7,9,11,13,15]){
      const p=sample(pattern[i],.024,.004)
      if(s>0)button(...p,.0075)
      else line(thread,.0013,[[p[0],p[1]-.006,p[2]],[p[0],p[1]+.006,p[2]]])
    }
    // Yoke, rear box pleat and topstitched shoulder line.
    for(const i of [10,11]){
      const y=pattern[i].slice()
      y[0]=.334+(i-10)*.005
      y[1]=.206;y[2]=.141
      line(i===10?indigo:sand,i===10?.0022:.001,seq(13,j=>sample(y,.51+j*.49/12,.004)))
    }
    line(indigo,.0018,pattern.slice(4,12).map(r=>sample(r,.976,.002)))
    line(sand,.001,pattern.slice(5,12).map(r=>sample(r,.983,.0025)))
    // Turned collar leaves the undershirt neckline visible between lapels.
    const collar=[
      [[.041,.431,-.115],[.087,.384,-.136],[.119,.374,-.109]],
      [[.048,.448,-.104],[.085,.423,-.111],[.119,.418,-.093]],
      [[.061,.471,-.075],[.084,.464,-.08],[.112,.454,-.068]],
      [[.066,.496,-.024],[.086,.48,-.019],[.111,.46,-.014]]]
      .map(row=>row.map(([x,y,z])=>[s*x,y,z]))
    grid(washed,collar,0,s<0)
    line(indigo,.003,collar.map(a=>a[2]))
    line(sand,.0015,[collar[0][0],collar[0][1],...collar.map(a=>a[2])])
  }
  loft(washed,[[.456,.091,.081],[.466,.092,.078],[.497,.071,.068]],
    1,(p,a)=>{p[1]-=.047*Math.max(0,cos(a))**1.15})
  // Patch breast pocket, sloped point and a doubled mouth.
  const chest=(u,y,d=.005)=>{
    const x=-(.081+u*.099)
    return [x,y,-.139*Math.sqrt(Math.max(.01,1-(x/.203)**2))-.004-d]
  }
  function strip(y,d){return seq(11,j=>chest(j/10,y,d))}
  const bottom=seq(11,j=>chest(j/10,.138+.018*Math.abs(j/5-1)))
  grid(denim,[bottom,strip(.191,.01),strip(.272,.009),strip(.288,.008)],0,true)
  grid(washed,[strip(.266,.012),strip(.292,.012)],0,true)
  for(const y of [.268,.287])line(sand,.0013,strip(y,.014))
  line(sand,.0013,[chest(0,.286,.014),chest(0,.213,.012),...bottom,chest(1,.218,.012),chest(1,.286,.014)])
  use('Spine','strap')
  // Continuous shoulder-to-hip webbing. Transverse vectors are derived
  // from the fabric normal, so the ribbon also has width over the shoulder.
  const web=[
    [.165,.074,.157],[.187,.063,.095],[.195,.063,.018],[.188,.078,-.053],
    [.154,.098,-.11],[.118,.136,-.145],[.075,.193,-.155],[.03,.249,-.155],
    [-.014,.304,-.158],[-.061,.363,-.153],[-.097,.41,-.13],
    [-.12,.451,-.088],[-.133,.47,-.052],[-.134,.482,.004],
    [-.13,.474,.064],[-.111,.438,.116],[-.08,.367,.144],
    [-.042,.315,.152],[.004,.25,.151],[.058,.166,.15],[.079,.127,.143]
  ]
  const ribbon=new T.CatmullRomCurve3(web.map(p=>new T.Vector3(...p)))
  const rows=seq(65,i=>{
    const t=i/64,p=ribbon.getPoint(t),dir=ribbon.getTangent(t)
    const normal=new T.Vector3(p.x,.15*Math.max(0,1-Math.abs(p.y-.49)/.09),p.z*1.37).normalize()
    const a=dir.clone().cross(normal).normalize()
    return [-.0225,-.018,.018,.0225].map(w=>
      p.clone().addScaledVector(a,w).addScaledVector(normal,Math.abs(w)>.02?0:.002).toArray())
  })
  grid(straps,rows)
  for(const j of [0,3])line(0x3e3a3e,.0018,rows.map(r=>r[j]),0,72)
  // Two-piece adjuster, with a short overlapping tail.
  for(const s of signs){
    line(trim,.003,[[.077+s*.020,.204+s*.016,-.161],[.039+s*.02,.252+s*.016,-.161]])
    line(clip,.0035,[[.058+s*.019-.021,.228-s*.024-.016,-.163],[.058+s*.019+.021,.228-s*.024+.016,-.163]],2)
  }
  box(straps,.058,.227,-.16,.042,.029,.008,.002,.66)
  // Pack sits on the right rear flank, with an asymmetric curved top,
  // separate front pouch and elastic edge piping.
  use('Spine','bag')
  const packStart=parts.map(a=>a.length)
  loft(canvas,[[-.111,.094,.032],[-.105,.118,.041],[-.087,.131,.051],
    [-.054,.135,.052],[.048,.135,.052],[.082,.126,.049],[.096,.114,.044],[.103,.088,.037]],.48)
  loft(0x342f30,[[-.093,.091,.023,.039],[-.084,.112,.027,.039],
    [-.07,.121,.027,.039],[.016,.121,.027,.039],[.034,.118,.026,.039],[.045,.105,.018,.039]],.42)
  const arc=[[-.127,-.062,.038],[-.126,.05,.039],[-.109,.085,.037],[0,.101,.033],
    [.106,.086,.037],[.129,.054,.032],[.13,-.066,.037]]
  line(trim,.004,arc)
  line(clip,.0016,arc.map(([x,y,z])=>[x,y-.006,z+.001]))
  line(trim,.0038,[[-.116,.022,.061],[0,.02,.067],[.116,.022,.061]])
  line(0x514b49,.0012,[[-.115,.016,.062],[0,.014,.068],[.115,.016,.062]])
  for(const [x,y,z] of [[.063,.098,.038],[.081,.096,.038],[-.084,.023,.067]]){
    box(0x73706c,x,y,z,.009,.007,.009,.0018,0,2)
    line(trim,.0019,[[x-.003,y,z+.005],[x-.002,y-.028,z+.007],[x+.005,y-.031,z+.007],[x+.003,y,z+.005]])
  }
  for(const s of signs){
    box(straps,s*.128,.058,.004,.029,.046,.035,.008)
    box(clip,s*.126,.088,.007,.023,.026,.027,.005,0,2)
  }
  parts.forEach((list,i)=>list.slice(packStart[i]).forEach(g=>g.rotateZ(-.13).rotateY(.50).translate(.115,.053,.152)))

  for(const s of signs){
    const tag=s<0?'L':'R'
    use('Upper'+tag,'sleeve')
    // Relaxed dropped shoulder. Farther down the sleeve the folds become
    // wider and wrap around the elbow, tucked into a turned-back cuff.
    const upper=[[.039,.032,.041,.001,-.024*s],[.031,.052,.065,.005,-.009*s],
      [.011,.068,.078,.006,s*.003],[-.028,.079,.085,.007,.014*s],
      [-.086,.084,.09,.004,.024*s],[-.135,.083,.094,.003,.03*s],
      [-.178,.081,.09,0,.037*s],[-.209,.086,.097,.001,.042*s],
      [-.233,.081,.093,.006,.047*s],[-.251,.087,.098,.005,.048*s],
      [-.264,.084,.092,.008,.05*s],[-.29,.086,.092,.008,.048*s],
      [-.31,.079,.085,.007,.048*s],[-.333,.069,.072,.004,.048*s],[-.351,.046,.056,.003,.048*s]]
    loft(denim,upper,.93,fabric(.0027,.007))
    use('Lower'+tag,'sleeve')
    loft(denim,[[.053,.05,.064,.003],[.026,.074,.082,.002],[.004,.084,.091,-.001,s*.003],
      [-.017,.08,.09,-.006,s*.006],[-.035,.087,.09,-.008,s*.009],
      [-.055,.071,.082,-.009,s*.009],[-.08,.064,.073,-.014,s*.009]],.93,fabric(.003,.01))
    loft(facing,[[-.111,.058,.068,-.014,s*.009],[-.103,.071,.079,-.014,s*.009],
      [-.094,.08,.085,-.014,s*.009],[-.072,.083,.09,-.014,s*.009],[-.052,.08,.087,-.014,s*.009],
      [-.043,.075,.082,-.014,s*.009],[-.038,.064,.071,-.014,s*.009]],.96,(p,a)=>{
        p[1]+=.008*s*sin(a)+.005*cos(2*a)
        p[0]+=.002*sin(4*a);p[2]+=.002*sin(5*a)
      })
    loft(0x677493,[[-.114,.054,.061,-.014,.009*s],[-.105,.066,.073,-.014,.009*s]],.96)
    use('Lower'+tag,'skin')
    loft(skin,[[-.068,.048,.055,-.012,.009*s],[-.115,.049,.056,-.013,.006*s],
      [-.152,.0435,.051,-.014,.004*s],[-.218,.034,.039,-.018,.002*s],
      [-.246,.031,.036,-.021],[-.268,.032,.037,-.022],[-.288,.034,.041,-.023],
      [-.317,.032,.047,-.023],[-.335,.029,.04,-.022]],.92,null,18,1)
    for(let j=0;j<4;j++){
      const z=-.055+j*.0214
      const end=[-.395,-.409,-.404,-.389][j]
      const rad=[.0115,.012,.011,.0105][j]
      const path=[[s*.006,-.315,z],[s*.01,-.35,z-.003],[-s*.001,end+.016,z+.001],[-s*.018,end,z+.004]]
      line(skin,rad,path,1,9)
      oval(skin,...path[3],rad*.96,rad*.91,rad*.94)
    }
    line(skin,.015,[[.004*s,-.277,-.045],[.008*s,-.302,-.067],[-.002*s,-.333,-.074],[-.012*s,-.346,-.068]])
    oval(skin,-.012*s,-.346,-.068,.014,.014,.013)

    use('Thigh'+tag,'pants')
    const thigh=[[.057,.052,.061,0,-s*.009],[.006,.072,.082,0,-s*.006],
      [-.058,.081,.087,.004,-s*.005],[-.13,.089,.095,.003,.001*s],[-.185,.092,.101,-.001,.005*s],
      [-.264,.091,.097,-.004,.008*s],[-.337,.088,.091,-.011,.009*s],
      [-.369,.091,.098,-.006,.007*s],[-.385,.087,.092,-.01,.007*s],
      [-.415,.087,.094,-.009,.004*s],[-.447,.079,.081,-.005,.003*s],
      [-.47,.065,.067,-.004]]
    loft(jeans,thigh,.87,fabric(.0024,.006))
    line(hem,.002,thigh.slice(1,-1).map(([y,w,d,z=0,x=0])=>[x+s*w,y,z]))


    use('Shin'+tag,'pants')
    loft(jeans,[[.064,.066,.074,-.009],[.029,.083,.086,-.006],[0,.085,.092,-.002],
      [-.027,.083,.085,.002],[-.055,.089,.096,.012,.001*s],[-.085,.083,.089,.009,.004*s],
      [-.146,.083,.091,.014,.006*s],[-.211,.082,.09,.012,.005*s],[-.289,.085,.091,.01,.003*s],
      [-.332,.085,.096,.004],[-.351,.089,.099,.003],[-.366,.081,.091,.002],
      [-.387,.088,.099,.004],[-.402,.082,.093,.001],[-.422,.089,.099,.001],[-.445,.086,.095,0]],
      .88,(p,a,i)=>{
        p[0]+=.0025*sin(a*5+p[1]*16);p[2]+=.003*cos(a*7+p[1]*8)
        p[1]+=.008*sin(2*a+i*.67)+.008*s*cos(a+.3*i)
      })
    line(hem,.002,[[s*.086,.018,-.002],[s*.09,-.107,.006],[s*.09,-.204,.009],[s*.086,-.333,0],[s*.088,-.418,.01]])
    line(hem,.002,seq(27,i=>{
      const a=tau*i/26
      return [.089*sin(a),-.433+.008*sin(2*a)+.008*s*cos(a),-.097*cos(a)]
    }))
    use('Shoe'+tag,'shoes')
    loft(0xbaa894,[[-.093,.054,.131,-.058],[-.088,.061,.144,-.06],[-.08,.062,.146,-.06]],.72)
    loft(sole,[[-.083,.061,.143,-.059],[-.077,.064,.147,-.059],[-.053,.065,.149,-.06],[-.045,.064,.149,-.06]],.72)
    loft(cotton,[[-.049,.063,.147,-.058],[-.036,.062,.146,-.058],[-.023,.061,.142,-.058],
      [-.012,.055,.125,-.049],[.014,.052,.092,-.029],[.032,.049,.069,-.009]],.79)
    for(const q of signs){
      line(suede,.004,[[q*.056,-.036,-.154],[q*.06,-.022,-.095],[q*.056,.005,-.066]])
      line(sole,.002,[[q*.057,-.041,-.141],[q*.061,-.032,-.093],[q*.058,-.012,-.062]])
    }
    for(let j=0;j<5;j++){
      const y=-.005+.0061*j,z=-.159+.015*j
      line(suede,.0036,[[-.033,y-.008,z],[0,y+.004,z-.004],[.033,y-.008,z+.006]])
    }
    for(let j=0;j<5;j++)box(0xcabcaa,0,-.092,.036-.041*j,.091,.002,.02,.0007)
  }

  for(const {bone,wear,sets} of batches.values()){
    sets.forEach((pieces,i)=>{
      if(!pieces.length)return
      const g=mergeGeometries(pieces)
      const mesh=new T.Mesh(g,materials[i])
      mesh.name='Denim_'+bone.name+'_'+i+(physical?'_'+wear:'')
      if(physical)mesh.userData.wear=wear
      mesh.castShadow=mesh.receiveShadow=true
      bone.add(mesh)
      if(!physical&&bone.name==='Spine')hangHem(mesh,group)
      for(const geo of pieces)geo.dispose()
    })
  }
  return group
}

// Lift only the half of the shirt over a rising thigh. The front, rear,
// stitches and placket share one continuous deformation in local metres.
// Evaluate before geometry submission, including the shadow pass.
function hangHem(mesh,group){
  const attr=mesh.geometry.attributes.position
  const rest=attr.array.slice(),ids=[]
  const legs=['ThighL','ThighR'].map(name=>group.getObjectByName(name))
  for(let i=0;i<rest.length;i+=3)if(rest[i+1]<.115)ids.push(i)
  let prevL,prevR
  const smooth=T.MathUtils.smoothstep
  mesh.updateMatrixWorld=function(force){
    const a=legs[0].rotation.x,b=legs[1].rotation.x
    if(a!==prevL||b!==prevR){
      prevL=a;prevR=b
      for(const j of ids){
        const x=rest[j],y=rest[j+1],z=rest[j+2]
        const q=z<0?1:-1
        const mix=smooth(x,-.082,.082)
        const move=t=>smooth(q*t,.02,1.22)
        const lift=move(a)*(1-mix)+move(b)*mix
        const shape=smooth(.115-y,0,.222)
        const near=smooth(Math.abs(z),.018,.107)
        const amount=lift*shape*(.44+.56*near)
        attr.array[j]=x*(1+.087*shape*lift)
        attr.array[j+1]=y+.114*amount
        attr.array[j+2]=z-q*.067*amount
      }
      attr.needsUpdate=true
    }
    T.Mesh.prototype.updateMatrixWorld.call(this,force)
  }
}
