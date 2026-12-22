// Original map-scale meshes. Meters, +Y up, +Z forward. The traffic envelope
// and the common axle centres determine the proportions, not factory dimensions.
// Hyundai's exterior references (no image data, logos or production CAD):
// https://www.hyundai.com/kr/ko/e/vehicles/the-new-grandeur/intro
// Grandeur: continuous high running lamp, lower optics and wide grille.
// https://www.hyundai.com/kr/ko/e/vehicles/ioniq5/intro
// https://www.hyundai.com/worldwide/ko/brand-journal/ioniq/ioniq5
// IONIQ 5: pixel lamps, flush handles, faceted side and short rear hatch.
const rubber=0x151b21,trim=0x262e38,chrome=0xb2bcc4,alloy=0x8794a1
const glass=0x365369,light=0xe6f4ff,tail=0xb93332
const sides=[-1,1]
const lerp=(a,b,t)=>a+(b-a)*t

// Revolve a quarter circle at each corner in the horizontal plane.
function surround(y,w,back,front,r){
  const points=[]
  for(const x of [1,-1]){
    for(const z of [x,-x]){
      for(let i=0;i<=4;i++){
        const a=i*Math.PI/8
        points.push([x*(w-r+r*(x===z?Math.sin(a):Math.cos(a))),y,
          (z>0?front:back)+z*r*((x===z?Math.cos(a):Math.sin(a))-1)])
      }
    }
  }
  return points
}

export function hyundai(body,kind){
  const {face,shell,box,geometry}=body
  const ev=kind===1
  const axle=ev?.35:.318
  const width=ev?.90:.881,w=width-.047,end=ev?2.30:2.27
  const height=ev?1.69:1.45,waist=ev?1.016:.876
  const archRadius=axle+.033
  const rim=ev?0x687583:null
  const deck=end-.054
  // Sweep the body along Z. At each axle the lower contour follows an open
  // wheel arch; the returned inner liner ends behind the shared tyre mesh.
  const profile=(z,lip)=>{
    const taper=Math.max(0,(Math.abs(z)-(deck-.31))/.31)
    const x=w-(ev?.084:.093)*taper*taper
    const belt=waist-(z>0?.074:.035)*taper
    const right=[
      [x-.234,.164],[x-.222,lip-.021],[x-.031,lip],
      [x-.003,lip+.014],[x,lip+.056],[x,belt-.099],
      [x-.012,belt-.048],[x-.046,belt-.005],[x-.11,belt+.023],
      [x*.6,belt+.046],[x*.30,belt+.059]
    ]
    return right.map(([a,b])=>[a,b,z]).concat(right.slice().reverse().map(([a,b])=>[-a,b,z]))
  }
  let last
  function station(z,low=.203,arch=false){
    const section=profile(z,low)
    if(!last){
      // The wheel cavities are absent here, so this end cap is convex above
      // the sill. Close the bumper with transverse strips, not a centre fan.
      cap(section,false)
    }else{
      for(let j=0;j<section.length;j++){
        const k=(j+1)%section.length,band=Math.min(j,section.length-2-j)
        const paint=band<2?rubber:band<=3?(arch?rim:ev?alloy:trim):null
        face(paint,[last[j],last[k],section[k],section[j]])
      }
    }
    last=section
  }
  function cap(s,front){
    for(let i=0;i<10;i++){
      const a=[s[i],s[i+1],s[20-i],s[21-i]]
      face(i<2?trim:null,front?a:a.reverse())
    }
  }
  for(const z of [-deck,-deck+.045,-deck+.106,-deck+.205])station(z)
  for(const centre of [-1.38,1.38]){
    station(centre-archRadius-.012)
    for(let j=0;j<=16;j++){
      const angle=j*Math.PI/16
      station(centre-archRadius*Math.cos(angle),axle+archRadius*Math.sin(angle),true)
    }
    station(centre+archRadius+.012,.203,true)
  }
  for(const z of [deck-.205,deck-.106,deck-.045,deck])station(z)
  cap(last,true)

  // Curved glass, painted pillars and roof shoulders share their ring edges.
  const back=ev?-2.11:-1.845,nose=ev?1.342:1.287
  const rearTop=ev?-1.666:-.996,frontTop=ev?.663:.476
  const lower=w-.064,upper=ev?.672:.629
  const glassLow=waist+.053,glassHigh=height-.084
  const rad=ev?.152:.127
  function section(t){
    return surround(lerp(glassLow,glassHigh,t),lerp(lower,upper,t)+.021*Math.sin(t*Math.PI),
      lerp(back,rearTop,t)-.027*Math.sin(t*Math.PI),
      lerp(nose,frontTop,t)+.03*Math.sin(t*Math.PI),rad)
  }
  let base=surround(waist-.012,lower+.021,back-.01,nose+.01,rad)
  for(const t of [0,.055,.40,.73,.955,1]){
    const top=section(t)
    for(let j=0;j<base.length;j++){
      const k=(j+1)%base.length
      const corner=j%5<4
      const c=t===0?(ev?trim:chrome):t===1||t===.055?rubber:
        corner?(ev&&j>=5&&j<14?trim:null):glass
      face(c,[base[j],base[k],top[k],top[j]])
    }
    base=top
  }
  for(const [rise,cut] of [[.046,.025],[.071,.072],[.084,.159]]){
    const top=surround(glassHigh+rise,upper-cut,rearTop+cut,frontTop-cut,rad)
    shell(null,base,top)
    base=top
  }
  face(ev?0x263b4a:null,base)
  for(const s of sides){
    // Shared side windows are divided by the B and quarter pillars.
    for(const [bottom,top,width] of [[-.036,-.11,.095],[ev?-1.56:-1.209,ev?-1.27:-.745,ev?.105:.044]]){
      let previous
      for(const t of [0,.055,.40,.73,.955,1]){
        const x=s*(lerp(lower,upper,t)+.021*Math.sin(t*Math.PI)+.003)
        const y=lerp(glassLow,glassHigh,t),z=lerp(bottom,top,t)
        const edge=[[x,y,z+s*width/2],[x,y,z-s*width/2]]
        if(previous)face(rubber,[...previous,edge[1],edge[0]])
        previous=edge
      }
    }
    // The joint highlight, sill, handles and mirror stay within the
    // simulation's turning envelope. Only the mirror extends beyond the tyre.
    const panel=(c,offset,coords)=>{
      const p=coords.map(([z,y])=>[s*(w+offset),y,z])
      face(c,s===1?p:p.reverse())
    }
    const limit=waist-.106
    for(const z of [-.926,-.035,.928]){
      const k=z===-.035?-.04:Math.sign(z)*.045
      panel(0x4b535b,.001,[[z+.004,.273],[z-.004,.273],[z+k-.004,limit],[z+k+.004,limit]])
    }
    for(const z of [-.747,.136]){
      box(trim,s*(w+.0018),limit-.049,z,.006,.035,.183)
      box(ev?null:chrome,s*(w+.006),limit-.045,z,.008,.021,.15)
    }
    box(ev?alloy:chrome,s*(w-.004),.265,0,.015,.023,1.889)
    if(ev){
      // Pressed diagonal across the door, tapering at both ends.
      panel(alloy,.003,[[.916,.286],[-.91,limit-.09],[.15,.558]])
      panel(0x526476,.002,[[.914,.277],[-.914,limit-.12],[-.91,limit-.09]])
      for(let i=0;i<11;i++){
        const z=-.89+i*.056
        panel(trim,.005,[[z+.018,.279],[z,.279],[z+.051,.34],[z+.065,.34]])
      }
    }
    const mirrorZ=ev?.96:.97
    box(trim,s*(w-.029),glassLow+.048,mirrorZ,.118,.045,.078)
    const mx=s*(width-.034)
    const mirror=(y,span)=>surround(y,span,mirrorZ-.105,mirrorZ+.054,.023)
      .map(([x,v,z])=>[x+mx,v,z])
    const lo=mirror(glassLow+.038,.049),mid=mirror(glassLow+.066,.064),hi=mirror(glassLow+.124,.054)
    face(trim,[...lo].reverse())
    shell(trim,lo,mid)
    shell(null,mid,hi)
    face(null,hi)
    box(glass,mx,glassLow+.083,mirrorZ-.106,.084,.054,.004)
  }

  // Slender end-mounted features conform to the bumper's shallow bow.
  // Each pod has a body behind the lens, with a separate dark surround.
  function strip(dir,c,x0,x1,y0,y1,depth,flare=0){
    const point=(x,y)=>[x,y,dir*(deck+depth-.027*x*x)]
    const p=[point(x0,y0),point(x1,y0),point(x1+flare,y1),point(x0-flare,y1)]
    face(c,dir===1?p:p.reverse())
  }
  for(const dir of sides){
    const front=dir===1
    const bumper=front?.285:.277
    box(trim,0,bumper,dir*(deck+.008),1.41,.115,.026)
    strip(dir,alloy,-.641,.641,bumper-.045,bumper-.024,.038)
    if(ev){
      const z=front?.812:.855
      box(trim,0,z,dir*(deck+.004),1.454,.209,.013)
      strip(dir,0x121e28,-.713,.713,z-.083,z+.084,.029)
      for(const s of sides){
        const lamps=front?2:5
        for(let j=0;j<lamps;j++){
          const x=s*(.603-j*(front?.138:.063))
          if(front){
            // Four open-centred pixel lamps.
            for(const q of sides){
              strip(dir,light,x-.061,x+.061,z+q*.053-.008,z+q*.053+.008,.04)
              strip(dir,light,x+q*.053-.008,x+q*.053+.008,z-.045,z+.045,.04)
            }
          }else{
            for(const q of sides)strip(dir,tail,x-.027,x+.027,z+q*.031-.026,z+q*.031+.026,.04)
          }
        }
        box(trim,s*.615,.442,dir*(deck+.004),.206,.184,.024)
        for(let k=0;k<5;k++){
          const x=s*(.546+.032*k)
          strip(dir,front?alloy:tail,x-.008,x+.008,.376,.509,.04)
        }
      }
      strip(dir,alloy,-.523,.523,.31,.454,.041,.046)
      strip(dir,trim,-.38,.38,.311,.363,.045,.016)
    }else{
      const z=front?.758:.788
      box(trim,0,z,dir*(deck+.005),1.462,.078,.019)
      for(let i=0;i<12;i++){
        const x=-.724+i*1.448/12
        strip(dir,front?light:tail,x,x+1.448/12,z-.016,z+.016,.044)
      }
      if(front){
        strip(dir,rubber,-.646,.646,.318,.655,.024,.036)
        // Dark inset grille with offset lozenges and chamfer highlights.
        for(let j=0;j<5;j++){
          for(let i=0;i<14;i++){
            const x=(i-6.5)*.076+(j%2?0:.025),y=.349+j*.066
            const at=(u,v)=>[x+u,y+v,deck+.034-.027*(x+u)**2]
            const shape=[at(-.034,0),at(0,-.028),at(.034,0),at(0,.028)]
            face(0x323f49,shape.slice(0,3))
            face(0x70808c,[shape[0],shape[2],shape[3]])
          }
        }
        for(const s of sides){
          const x=s*.624
          box(trim,x,.527,deck+.014,.14,.276,.042)
          for(let j=0;j<2;j++){
            box(glass,x,.464+.119*j,deck+.037,.105,.107,.007)
            box(light,x,.464+.119*j,deck+.042,.08,.046,.007)
          }
        }
      }else{
        box(trim,0,.383,-deck-.009,1.15,.099,.025)
        for(const s of sides)box(tail,s*.623,.383,-deck-.008,.137,.038,.026)
      }
    }
    const plateY=front?(ev?.573:.46):.542
    box(trim,0,plateY,dir*(deck+.043),.395,.113,.014)
    box(0xdedfd9,0,plateY,dir*(deck+.052),.369,.09,.004)
  }
  if(ev){
    // A small roof spoiler and a high third brake light above the hatch.
    box(trim,0,height-.071,rearTop-.044,1.211,.049,.213)
    box(tail,0,height-.075,rearTop-.153,.64,.019,.008)
  }else box(tail,0,waist+.138,back+.082,.477,.024,.037)
  return geometry()
}
