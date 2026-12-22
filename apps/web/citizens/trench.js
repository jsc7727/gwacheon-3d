// Short single-breasted mac. Walker local metres, Y up and -Z forward.
// Palette entries remain exact linear RGB after conversion from sRGB.
import * as T from 'three'

const shell=0xd5b996,lapel=0xe3c9a8,shadow=0xb99b78,edge=0xa68667
const dark=0x283646,fold=0x364757,dart=0x1e2937
const cotton=0xfff9f0,lining=0xe3ded4,skin=0xf3bc94
const calf=0x854d37,flap=0x9d6349,piping=0x542f24,brass=0xd1a05e
const loafer=0x3d2d2b,sole=0x251e21,burnish=0x65493c
const {PI,sin,cos,abs}=Math,tau=2*PI
const power=(x,p)=>Math.sign(x)*abs(x)**p

// Accumulate one indexed mesh per pivot. The outfit has no textures, skeleton
// duplication, extra draw per button, or per-frame mesh allocations.
function tailor(){
  const xyz=[],rgb=[],faces=[],joins=[]
  const tint=new T.Color()
  function point(c,p){
    tint.set(c)
    rgb.push(tint.r,tint.g,tint.b)
    xyz.push(...p)
    return xyz.length/3-1
  }
  function sheet(c,n,m,fn,closed=false){
    for(let i=0;i<n;i++)for(let j=0;j<=m;j++){
      const k=point(c,fn(i,j/m))
      if(i&&j)faces.push(k-m-2,k-1,k-m-1,k-m-1,k-1,k)
      if(closed&&j===m)joins.push([k-m,k])
    }
  }
  function strip(c,rows,n=4){
    sheet(c,rows.length,n,(i,t)=>{
      const [a,b]=rows[i]
      return a.map((v,k)=>v+(b[k]-v)*t)
    })
  }
  // Sections: elevation, half width, half depth, centre Z and lateral shift.
  function tube(c,rows,grain=0,shape=1,n=20,detail=null){
    const at=(i,u)=>{
      const [y,w,d,z=0,x=0]=rows[i],a=u*tau
      const ripple=grain*(.65*sin(7*a+y*12)+.35*cos(11*a-y*21))
      const p=[x+(w+ripple)*power(sin(a),shape),y,z-(d+ripple)*power(cos(a),shape)]
      if(detail)detail(p,a,i)
      return p
    }
    sheet(c,rows.length,n,at,true)
    return at
  }
  function ornament(c,g){
    const p=g.attributes.position,ids=new Int32Array(p.count).fill(-1)
    // SphereGeometry duplicates UV poles; unused vertices have no normals.
    for(const i of g.index.array){
      if(ids[i]<0)ids[i]=point(c,[p.getX(i),p.getY(i),p.getZ(i)])
      faces.push(ids[i])
    }
    g.dispose()
  }
  function seam(c,r,pts){
    const path=new T.CatmullRomCurve3(pts.map(p=>new T.Vector3(...p)))
    ornament(c,new T.TubeGeometry(path,Math.max(3,pts.length*2),r,5,false))
  }
  function oval(c,x,y,z,w,h,d){
    ornament(c,new T.SphereGeometry(1,10,7).scale(w,h,d).translate(x,y,z))
  }
  function finish(group,name,material){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
    g.setIndex(faces)
    g.computeVertexNormals()
    const n=g.attributes.normal,v=new T.Vector3(),w=new T.Vector3()
    for(const [a,b] of joins){
      v.fromBufferAttribute(n,a).add(w.fromBufferAttribute(n,b)).normalize()
      n.setXYZ(a,v.x,v.y,v.z);n.setXYZ(b,v.x,v.y,v.z)
    }
    const piece=new T.Mesh(g,material)
    piece.name='Trench_'+name
    piece.castShadow=piece.receiveShadow=true
    group.getObjectByName(name).add(piece)
  }
  return {tube,strip,sheet,seam,oval,finish}
}

const sides=[[-1,'L'],[1,'R']]
function jacket({tube,strip,sheet,seam,oval}){
  const rows=[
    [-.046,.203,.175,-.003],[-.04,.204,.175,-.003],[-.017,.196,.159,.001],
    [.035,.18,.14,.002],[.077,.167,.126],[.125,.159,.117],[.163,.158,.114],
    [.21,.164,.12,-.004],[.264,.18,.132,-.011],[.312,.188,.135,-.011],
    [.36,.195,.128,-.01],[.396,.204,.114,-.005],[.421,.201,.102],
    [.441,.179,.092],[.458,.132,.078],[.473,.083,.063,-.005],[.476,.049,.047,-.006]
  ]
  const hem=tube(shell,rows,.0016,.92,40,(p,a,i)=>{
    if(i<3)p[1]+=.007*sin(a*2)+.009*cos(a)
    if(i>10)p[1]-=.011*sin(a)**2
  })
  seam(shadow,.0015,Array.from({length:37},(_,i)=>hem(1,i/36)))
  // Panels are cut to the changing chest section. The white inset stays
  // under both folded lapels at the notch and above the fastening line.
  function front(i,x,offset=0){
    const [y,w,d,z=0]=rows[i]
    return [x,y,z-d*Math.max(0,1-abs(x/w)**(2/.92))**.46-offset]
  }
  const neck=[[7,.005,.019],[8,.019,.044],[9,.035,.074],[10,.05,.109],
    [11,.06,.121],[12,.066,.093],[13,.069,.118],[14,.068,.09],[15,.051,.066]]
  sheet(cotton,neck.length,12,(i,u)=>{
    const [j,w]=neck[i]
    return front(j,(u*2-1)*w,.005)
  })
  seam(lining,.0017,neck.slice(0,6).map(([i])=>front(i,.003,.007)))
  for(const i of [8,10]){
    const [x,y,z]=front(i,.003,.008)
    oval(0xe2d7c5,x,y,z,.0045,.0045,.0025)
  }
  for(const [s] of sides){
    sheet(lapel,neck.length,6,(i,u)=>{
      const [j,a,b]=neck[i]
      return front(j,s*(a+(b-a)*u),.009+.004*sin(u*PI))
    })
    seam(shadow,.0018,neck.map(([i,a])=>front(i,s*a,.010)))
    seam(edge,.0013,neck.map(([i,,b])=>front(i,s*b,.009)))
    strip(cotton,[[front(10,.04*s,.012),front(10,.042*s,.012)],
      [front(12,.016*s,.013),front(12,.074*s,.016)],
      [front(14,.035*s,.012),front(14,.069*s,.015)],
      [front(15,.041*s,.01),front(15,.057*s,.013)]])
    // Slanted welt pockets remain part of the coat, clear of both thighs.
    const pocket=[front(2,.073*s,.004),front(3,.112*s,.006),front(4,.139*s,.004)]
    seam(edge,.0044,pocket)
    seam(lapel,.0046,pocket.map(([x,y,z])=>[x,y+.005,z-.002]))
  }
  seam(shadow,.0018,Array.from({length:8},(_,i)=>front(i,.016,.003)))
  for(const j of [2,4,7]){
    const [x,y,z]=front(j,-.004,.005)
    oval(piping,x,y,z,.011,.011,.004)
    oval(calf,x,y,z-.003,.008,.008,.003)
  }
  // Storm flap falls from the back of the shoulders. Keep the centre seam
  // and the curved, stitched yoke legible at a walking camera distance.
  function back(i,u){
    const [y,w,d,z=0]=rows[i],t=(2*u-1)*.91
    return [w*t,y,z+d*(1-abs(t)**(2/.92))**.46+.004]
  }
  const yoke=(i,u)=>{
    const p=back(i+9,u)
    p[1]-=.036*(1-abs(2*u-1))*(1-i/6)
    p[2]+=.016*(1-i/6)
    return p
  }
  sheet(lapel,7,24,yoke)
  seam(shadow,.0026,Array.from({length:17},(_,i)=>yoke(0,i/16)))
  oval(calf,0,.294,.145,.009,.009,.004)
  seam(shadow,.0013,rows.slice(0,9).map((_,i)=>back(i,.5)))
  sheet(shadow,2,26,(i,u)=>back(i+4,u))
  for(const [s] of sides){
    const u=.5+s*.28
    seam(lapel,.007,[back(3,u),back(4,u),back(5,u),back(6,u)])
  }
  // Cognac crossbody, with a bound edge, brass clasp and curved back strap.
  const path=new T.CatmullRomCurve3([
    [.145,.106,.155],[.093,.18,.139],[.032,.263,.162],[-.041,.341,.158],
    [-.109,.412,.105],[-.133,.459,.012],[-.115,.444,-.081],[-.066,.38,-.151],
    [-.008,.318,-.17],[.063,.228,-.14],[.128,.147,-.089],[.168,.102,-.041],
    [.175,.079,.048],[.158,.085,.121]].map(v=>new T.Vector3(...v)))
  function strap(i,t){
    const p=path.getPointAt(i/50),d=path.getTangentAt(i/50)
    const normal=new T.Vector3(1,0,0).addScaledVector(d,-d.x).normalize()
    return p.addScaledVector(normal,(t-.5)*.029).toArray()
  }
  sheet(calf,51,3,strap)
  for(const side of [0,1])seam(piping,.0016,Array.from({length:26},(_,i)=>strap(i*2,side)))
  const purse=tube(calf,[[-.066,.001,.001,.176,.102],[-.065,.076,.033,.176,.102],
    [-.054,.096,.047,.176,.102],[.045,.098,.045,.162,.104],
    [.073,.093,.043,.157,.104],[.087,.082,.035,.155,.104],[.091,.001,.001,.153,.104]],0,.42,28,
    (p)=>{p[1]-=.139*(p[0]-.104);p[2]-=.25*(p[0]-.104)})
  const lid=(j,u)=>{
    const [x,y,z]=purse(j+3,.31+u*.38)
    return [x,y-(j===0?.035:.001),z+.009]
  }
  sheet(flap,3,16,lid)
  seam(piping,.002,Array.from({length:13},(_,i)=>lid(0,i/12)))
  oval(brass,.104,.012,.221,.013,.008,.004)
}

function sleeve(upper,lower,s){
  upper.tube(shell,[[-.344,.043,.046,.006,.047*s],[-.313,.064,.067,.004,.048*s],
    [-.287,.071,.076,.006,.048*s],[-.245,.066,.071,.004,.045*s],
    [-.207,.07,.079,.003,.043*s],[-.139,.071,.079,.003,.034*s],
    [-.07,.077,.086,.001,.022*s],[-.014,.077,.085,.002,.012*s],
    [.011,.064,.077,0,.003*s],[.029,.051,.061,0,-.009*s],[.042,.024,.033,0,-.026*s]],
    .0018,.96,22)
  const {tube,oval,seam}=lower
  tube(shell,[[-.257,.052,.057,-.005],[-.248,.057,.06,-.005],
    [-.186,.058,.062,-.006],[-.124,.063,.066,-.004,.002*s],
    [-.081,.06,.063,-.002,.005*s],[-.054,.069,.074,.002,.006*s],
    [-.026,.064,.07,.003,.006*s],[.002,.067,.073,.006],[.04,.052,.057],[.057,.024,.034]],.0023,.96,22)
  tube(shadow,[[-.236,.058,.061,-.006],[-.202,.06,.065,-.006]])
  tube(lapel,[[-.232,.059,.063,-.006],[-.205,.061,.066,-.006]])
  oval(calf,.06*s,-.219,-.004,.004,.009,.009)
  tube(cotton,[[-.27,.041,.044,-.007],[-.264,.047,.053,-.007],[-.247,.05,.053,-.007]])
  tube(skin,[[-.353,.016,.029,-.007,-s*.004],[-.331,.023,.038,-.008,-s*.004],
    [-.309,.024,.038,-.011,-s*.003],[-.284,.022,.028,-.011],[-.252,.025,.029,-.008]],0,.88,16)
  for(let i=0;i<4;i++){
    const z=-.035+.018*i,y=[-.389,-.397,-.39,-.377][i]
    seam(skin,.009,[[-.004*s,-.328,z],[-.006*s,-.349,z],[-.01*s,y+.015,z+.002],[-.017*s,y,z+.005]])
    oval(skin,-.017*s,y,z+.005,.009,.009,.009)
  }
  seam(skin,.012,[[-.002*s,-.3,-.029],[-.015*s,-.318,-.052],[-.023*s,-.345,-.049]])
  oval(skin,-.023*s,-.345,-.049,.012,.011,.011)
}

function slacks(thigh,shin,foot,s){
  const top=thigh.tube(dark,[[-.484,.048,.055,-.005],[-.46,.064,.072,-.006],
    [-.426,.069,.077,-.004],[-.405,.073,.079,-.002],[-.382,.07,.078,-.003],
    [-.33,.075,.085],[-.251,.083,.095,.004],[-.174,.089,.105,.008],
    [-.109,.09,.11,.008],[-.055,.085,.104,.006],[.018,.077,.092,.003],[.059,.061,.077,.002]],
    .0014,.91,20,(p,a,i)=>{if(i<5)p[1]+=.008*sin(a*2+s*.65)})
  const bottom=shin.tube(dark,[[-.372,.055,.063,-.003],[-.365,.062,.068,-.005],
    [-.35,.062,.068,-.005],[-.318,.059,.065],[-.263,.064,.069,.003],
    [-.197,.07,.074,.008],[-.123,.072,.083,.007],[-.076,.07,.08,.003],
    [-.051,.067,.076,.003],[-.034,.07,.082,.002],[.005,.069,.077],[.045,.055,.06]],
    .0016,.92,20,(p,a,i)=>{if(i>=7&&i<=10)p[1]+=.008*cos(2*a-s*.56)})
  for(const [part,at,first,last] of [[thigh,top,2,9],[shin,bottom,1,10]]){
    const u=s<0?.75:.25
    const rows=Array.from({length:last-first+1},(_,i)=>i+first)
    part.seam(dart,.0017,rows.map(i=>at(i,u)))
    part.seam(fold,.0012,rows.map(i=>at(i,0)))
  }
  shin.tube(fold,[[-.375,.058,.066,-.004],[-.366,.063,.069,-.005],[-.352,.063,.069,-.005]],0,.9)
  shin.tube(dart,[[-.375,.058,.066,-.004],[-.365,.041,.046],[-.353,.039,.045]])
  shin.tube(skin,[[-.445,.038,.043],[-.397,.042,.046],[-.348,.041,.047]],0,1,16)
  const {tube,seam,oval}=foot
  // Low stacked heel and upturned welt, 93 mm below the unmodified ankle.
  tube(sole,[[-.093,.001,.001,.036],[-.093,.048,.042,.036],[-.072,.053,.047,.036]],0,.54)
  tube(sole,[[-.093,.001,.001,-.121],[-.093,.049,.073,-.121],[-.087,.059,.091,-.112],
    [-.074,.061,.139,-.062],[-.066,.062,.141,-.062]],0,.74,26)
  tube(burnish,[[-.069,.063,.142,-.062],[-.062,.064,.143,-.062],[-.056,.062,.141,-.062]],0,.73,26)
  tube(loafer,[[-.058,.061,.14,-.062],[-.044,.062,.138,-.062],[-.033,.06,.134,-.062],
    [-.017,.054,.101,-.033],[.008,.052,.081,-.011],[.018,.045,.06,-.002],[.01,.038,.043]],0,.81,26)
  seam(burnish,.0027,[[-.053,-.027,-.108],[-.047,-.036,-.166],[0,-.036,-.191],
    [.047,-.036,-.166],[.053,-.027,-.108]])
  seam(loafer,.006,[[-.051,-.02,-.092],[-.04,-.012,-.108],[0,-.008,-.112],
    [.04,-.012,-.108],[.051,-.02,-.092]])
  seam(brass,.0021,[[-.018,-.003,-.114],[0,-.003,-.114],[.018,-.003,-.114]])
  for(const x of [-.02,.02])oval(brass,x,-.003,-.114,.005,.004,.004)
}

export function outfit(group){
  const fabric=new T.MeshStandardMaterial({vertexColors:true,roughness:.83,side:T.DoubleSide})
  const shoes=new T.MeshStandardMaterial({vertexColors:true,roughness:.49,side:T.DoubleSide})
  const hips=tailor(),body=tailor()
  hips.tube(dark,[[-.081,.093,.075,.004],[-.058,.154,.114,.01],[-.006,.171,.122,.011],
    [.061,.161,.112,.003],[.124,.143,.096],[.139,.129,.083]],.001,.94,24)
  hips.finish(group,'Hips',fabric)
  jacket(body)
  body.finish(group,'Spine',fabric)
  for(const [s,side] of sides){
    const upper=tailor(),lower=tailor(),thigh=tailor(),shin=tailor(),foot=tailor()
    sleeve(upper,lower,s)
    slacks(thigh,shin,foot,s)
    upper.finish(group,'Upper'+side,fabric)
    lower.finish(group,'Lower'+side,fabric)
    thigh.finish(group,'Thigh'+side,fabric)
    shin.finish(group,'Shin'+side,fabric)
    foot.finish(group,'Shoe'+side,shoes)
  }
  return group
}
