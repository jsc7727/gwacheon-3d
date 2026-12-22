// Original, simplified traffic models in the existing collision envelopes.
// BMW Korea exterior references (G20 double kidney and slim lamps; G45
// taller grille, diagonal blades, upright tailgate and split roof spoiler).
// https://www.bmw.co.kr/ko/all-models/3-series/3-series-sedan/3-series-sedan-2024-g20-lci-ice.html
// https://www.bmw.co.kr/ko/all-models/x-series/x3/bmw-x3.html
// No downloaded meshes, logos or textures. Dimensions below are display estimates.
export function bmw(body,kind){
  const {face,shell,box,geometry}=body
  const suv=kind===1,W=suv?.90:.881,L=suv?2.30:2.27
  const radius=suv?.35:.318,arch=radius+.036,B=W-.047
  const belt=suv?1.04:.887,roof=suv?1.69:1.45,end=L-.052
  const black=0x161d24,soft=0x303b46,steel=0x637383,bright=0xafbec6
  const glass=0x365369,light=0xe6f4ff,tail=0xb93332
  const sides=[-1,1],mix=(a,b,t)=>a+(b-a)*t
  const ease=t=>Math.min(1,Math.max(0,t))**2
  const width=z=>B-.013-.006*Math.cos(z*2.23)-.143*ease((Math.abs(z)-1.76)/(end-1.76))
  const waist=z=>belt-.115*ease((z-.76)/(end-.76))-.047*ease((-z-1.48)/(end-1.48))
  function foot(z){
    const dz=Math.abs(Math.abs(z)-1.38)
    return dz<=arch+.00001?radius+Math.sqrt(Math.max(0,arch*arch-dz*dz)):.184
  }
  // Sweep a closed section through both wheel wells. The wheel openings
  // return into recessed dark liners instead of cutting into the tyres.
  function profile(z,s){
    const w=width(z),lo=foot(z),hi=waist(z)
    const dot=(x,y)=>[s*x,y,z]
    return [
      dot(0,.155),dot(W-.245,.155),dot(W-.24,lo),dot(w-.045,lo),
      dot(w-.012,lo+.024),dot(w-.004,lo+.051),
      dot(w-.027,mix(lo,hi,.40)),dot(w-.012,mix(lo,hi,.72)),
      dot(w,mix(lo,hi,.82)),dot(w-.017,mix(lo,hi,.87)),
      dot(w-.054,hi-.037),dot(w-.121,hi-.009),
      dot(w*.71,hi+.009),dot(w*.61,hi+.015),dot(w*.54,hi+.006),dot(0,hi+.019)
    ]
  }
  const zList=[-end,-end+.038,-end+.11,-1.895,-1.817,-.86,-.64,-.35,-.07,.18,.45,.68,.87,1.82,1.93,end-.11,end-.038,end]
  for(const side of sides){
    const z=side*1.38
    zList.push(z-arch-.013,z+arch+.013)
    for(let j=0;j<=10;j++)zList.push(z-arch*Math.cos(j*Math.PI/10))
  }
  zList.sort((a,b)=>a-b)
  for(const s of sides){
    const outward=(c,v)=>face(c,s===1?v:v.reverse())
    let last
    for(const z of zList){
      const p=profile(z,s)
      if(last)for(let j=0;j<p.length-1;j++){
        const colour=j<3?black:j===3||suv&&j===4?soft:null
        outward(colour,[last[j],last[j+1],p[j+1],p[j]])
      }
      last=p
    }
    for(const dir of sides){
      const p=profile(dir*end,s)
      for(let i=0;i<p.length-1;i++){
        const tri=[[0,.43,dir*end],p[i],p[i+1]]
        outward(i<3?soft:null,dir===1?tri:tri.reverse())
      }
    }
  }

  // Rounded A/C pillars are part of the loft itself. Glass and metal
  // meet on identical vertices, including the rear quarter-window kink.
  const front=suv?1.13:1.21,rear=suv?-2.085:-1.837
  const topFront=suv?.60:.485,topRear=suv?-1.783:-1.119
  const low=belt-.087,high=roof-(suv?.113:.079)
  function cabin(t,lip=0){
    const w=mix(B-.078,B-(suv?.171:.204),t)+.011*Math.sin(Math.PI*t)+lip
    const f=mix(front,topFront,t)+lip,r=mix(rear,topRear,t)-lip
    const y=mix(low,high,t)
    const pillar=mix(-.055,-.15,t)
    const kink=mix(rear+.38,topRear+.17,t)
    const right=[
      [0,y,f+.037],[w*.53,y,f+.029],[w*.86,y,f],
      [w*.939,y,f-.038],[w*.99,y,f-.122],
      [w,y,f-.174],[w,y,pillar+.067],[w,y,pillar-.067],
      [w-.008,y,kink+.037],[w-.009,y,kink-.015],
      [w-.015,y,r+.13],[w*.92,y,r+.04],[w*.80,y,r],
      [w*.53,y,r-.042],[0,y,r-.065]
    ]
    return [...right,...right.slice(1,-1).reverse().map(([x,y,z])=>[-x,y,z])]
  }
  const courses=[[0,0],[.068,.003],[.087,.007],[.113,.005],[.54,0],[.93,0],[.967,.001],[1,0]]
  let prev
  for(const [t,lip] of courses){
    const row=cabin(t,lip)
    if(prev)for(let i=0;i<row.length;i++){
      const j=(i+1)%row.length,k=Math.min(i,row.length-1-i)
      let mat=glass
      if(k===3||k===11||(!suv&&k===10))mat=null
      else if(k===6||k===8||k===4||k===2||t===.113||t===.967)mat=black
      else if(t<=.068||t===1)mat=null
      else if(t===.087)mat=k>3&&k<11?bright:soft
      else if(k===9)mat=0x293e50
      face(mat,[prev[i],prev[j],row[j],row[i]])
    }
    prev=row
  }
  const crown=roof-(suv?.052:.004)
  for(const t of [.48,.85,1]){
    const row=cabin(1).map(([x,,z])=>[x*(1-.163*t),mix(high,crown,Math.sin(t*Math.PI/2)),mix(z,-.35,.126*t)])
    shell(null,prev,row)
    prev=row
  }
  for(let i=0;i<prev.length;i++)face(null,[[0,crown,-.35],prev[i],prev[(i+1)%prev.length]])
  // A recessed dark panoramic panel and fine seal are confined to the roof.
  const roofMid=(topRear+topFront)*.5,depth=(topFront-topRear)*.67
  box(black,0,crown-.005,roofMid,.921,.012,depth)
  box(0x2b424e,0,crown-.003,roofMid,.872,.012,depth-.061)
  if(suv){
    box(null,0,crown-.072,topRear-.128,1.148,.075,.232)
    box(tail,0,crown-.086,topRear-.249,.55,.023,.012)
  }

  // Front and rear inscriptions are drawn directly in a signed fascia
  // frame. Mirror winding as well as position, including recessed rims.
  for(const s of sides){
    function panel(dir,c,shape,h=.019){
      const coords=shape.map(([x,y])=>[s*x,y,dir*(end+h)])
      face(c,s*dir===1?coords:coords.reverse())
    }
    function bezel(dir,shape,c,scale,metal){
      const mx=shape.reduce((n,p)=>n+p[0],0)/shape.length
      const my=shape.reduce((n,p)=>n+p[1],0)/shape.length
      const inset=shape.map(([x,y])=>[mix(mx,x,scale),mix(my,y,scale)])
      const project=(arr,d)=>arr.map(([x,y])=>[s*x,y,dir*(end+d)])
      const orient=arr=>s*dir===1?arr:arr.reverse()
      const rim=orient(project(shape,.036)),inside=orient(project(inset,.039))
      shell(metal,orient(project(shape,-.004)),rim)
      shell(metal,rim,inside)
      shell(soft,inside,orient(project(inset,.023)))
      panel(dir,c,inset,.023)
    }
    const mid=suv?.675:.586,h=suv?.158:.118,outer=suv?.365:.328
    const kidney=[[.06,mid-h],[outer-.06,mid-h+.011],[outer-.012,mid-h+.043],
      [outer,mid+h-.038],[outer-.044,mid+h],[.053,mid+h-.002],[.011,mid+h-.043],[.018,mid-h+.043]]
    bezel(1,kidney,0x0a1016,.886,bright)
    for(let i=0;i<8;i++){
      const x=.049+i*(outer-.108)/7
      const z=suv&&i>=3?.033:.009
      panel(1,i%2===0?steel:soft,[[x-z,mid-h+.032],[x-z+.011,mid-h+.032],
        [x+.015,mid+h-.027],[x+.004,mid+h-.027]],.031)
    }
    const a=outer+.021,base=mid+(suv?.018:.003)
    const lamp=[[a+.035,base-.016],[.624,base+.012],[.672,base+.055],
                [.66,base+.151],[a,base+.106]]
    bezel(1,lamp,0x17283b,.915,steel)
    for(const x of [a+.026,a+.148]){
      const y=base+.014+(x-a)*.098
      panel(1,0x8095a5,[[x,y],[x+.074,y],[x+.074,y+.06],[x,y+.06]],.029)
      panel(1,light,[[x-.005,y+.014],[x+.068,y],[x+.071,y+.022],[x-.003,y+.035]],.041)
      panel(1,light,[[x+.068,y],[x+.091,y+.061],[x+.072,y+.072],[x+.051,y+.011]],.042)
    }
    const valance=suv?.478:.415
    bezel(1,[[.01,.239],[.453,.244],[.372,valance-.016],[.009,valance]],black,.91,soft)
    bezel(1,[[.515,.247],[.649,.264],[.66,valance+.063],[.566,valance]],black,.85,soft)
    for(let i=0;i<3;i++)box(steel,s*.185,.275+i*.039,end+.03,.302,.009,.012)
    const red=suv?.815:.712
    bezel(-1,[[.208,red-.039],[.561,red-.07],[.666,red-.025],[.673,red+.088],
      [.517,red+.109],[.207,red+.035]],0x641d29,.918,black)
    panel(-1,tail,[[.23,red+.007],[.63,red+.043],[.64,red+.077],[.23,red+.034]],.041)
    panel(-1,tail,[[.516,red-.034],[.631,red-.018],[.643,red+.072],[.611,red+.06]],.042)
    panel(-1,0xc3cbd0,[[.33,red-.017],[.51,red-.003],[.51,red+.013],[.33,red]],.037)
    box(black,s*.511,.262,-end-.021,.237,.096,.047)
    box(steel,s*.511,.264,-end-.044,.166,.057,.01)
    box(0x8f2632,s*.576,.398,-end-.01,.157,.032,.025)

    // Panel gaps follow the same shoulder profile as the main shell.
    for(const z of [-.99,-.055,.971]){
      const strip=t=>profile(t,s).slice(5,11).map(([x,y,u])=>[x+.003*s,y,u])
      const p=strip(z),q=strip(z+.009)
      for(let i=0;i<p.length-1;i++){
        const edge=[p[i],p[i+1],q[i+1],q[i]]
        face(0x50565a,s>0?edge:edge.reverse())
      }
    }
    for(const z of [-.871,.104]){
      const y=mix(.184,waist(z),.76)
      box(soft,s*(width(z)-.006),y,z,.012,.043,.16)
      box(bright,s*width(z),y+.006,z,.011,.024,.14)
    }
    box(soft,s*(B-.037),.214,0,.033,.07,1.91)
    box(black,s*(B-.067),belt+.042,front-.317,.112,.05,.104)
    box(null,s*(W-.056),belt+.093,front-.288,.169,.089,.125)
    box(steel,s*(W-.056),belt+.093,front-.356,.144,.064,.012)
    if(suv)box(steel,s*.506,roof-.029,roofMid,.034,.046,depth+.39)
  }
  box(black,0,.421,-end-.017,.481,.136,.038)
  box(0xdce1e4,0,.424,-end-.04,.443,.106,.013)
  box(black,0,suv?.50:.452,end+.037,.398,.098,.014)
  box(0xdce1e4,0,suv?.50:.452,end+.046,.373,.078,.009)
  return geometry()
}
