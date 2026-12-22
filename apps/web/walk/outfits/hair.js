// Walker Head space. Controls are millimetres, forward is -Z.
// The dark foundation follows the hairline, leaving the silhouette, part
// and strand highlights to independently swept, tapering locks.
import * as T from 'three'

const styles=new Map()
const {PI,sin,cos,abs,pow}=Math
const tau=PI*2
const vector=(...xyz)=>new T.Vector3(...xyz)
const sides=[-1,1]
const fade=T.MathUtils.smoothstep

function batch(roughness){
  const xyz=[],rgb=[],tri=[]
  function grid(steps,cols,point,wrap=false){
    const first=xyz.length/3,stride=wrap?cols:cols+1
    for(let i=0;i<=steps;i++){
      for(let j=0;j<stride;j++){
        const [v,c,value=1]=point(i/steps,j/cols,i,j)
        xyz.push(v.x*.001,v.y*.001,v.z*.001)
        rgb.push(c.r*value,c.g*value,c.b*value)
        if(i<steps&&j<cols){
          const a=first+i*stride+j,b=first+i*stride+(j+1)%stride
          tri.push(a,a+stride,b+stride,a,b+stride,b)
        }
      }
    }
  }
  function mesh(name){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
    g.setIndex(tri)
    g.computeVertexNormals()
    g.computeBoundingBox()
    const m=new T.MeshStandardMaterial({vertexColors:true,roughness,side:T.DoubleSide})
    const result=new T.Mesh(g,m)
    result.name=name
    result.castShadow=result.receiveShadow=true
    return result
  }
  return {grid,mesh}
}

function locks(style){
  const long=['F','Bob','Pony','Bun'].includes(style),cap=style==='G'||style==='Beanie'
  const base=new T.Color(long?0x30201e:0x21191a)
  const brown=new T.Color(long?0x4d3430:cap?0x342423:0x392a29)
  const sheen=new T.Color(long?0x7b5143:0x67504b)
  const {grid,mesh}=batch(.53)
  // Crown to forehead, temples and nape. Pull the rim up around the ear.
  grid(23,72,(t,u)=>{
    const a=tau*u,lateral=Math.min(a,tau-a)
    const end=.87+.74*fade(lateral,.23,1.47)+.89*fade(lateral,1.55,2.5)
    const v=.005+t*end
    const lobe=sin(v)*(.99+.009*sin(12*a+v)+.006*cos(a*39+3*v))
    const size=cap?156:161
    return [vector(size*sin(a)*lobe,120+(cap?168:175)*cos(v),-size*cos(a)*lobe),
      base,.86+.17*cos(3*v+21*a)]
  },true)

  let serial=0
  // The broad side of each lock lies across the direction of travel.
  // Parallel transport keeps the fluted cross-section stable through curls.
  function lock(path,width,depth,level=1,steps=17,cols=16){
    const phase=++serial*1.273
    const curve=new T.CatmullRomCurve3(path.map(p=>vector(...p)))
    const frames=[]
    let side
    for(let i=0;i<=steps;i++){
      const t=i/steps,c=curve.getPoint(t),d=curve.getTangent(t)
      if(!side){
        const n=vector(c.x,(c.y-120)*.75,c.z).normalize()
        side=vector().crossVectors(d,n)
        if(side.lengthSq()<.01)side.crossVectors(d,vector(1,0,0))
      }
      side.addScaledVector(d,-d.dot(side)).normalize()
      const wide=side.clone().applyAxisAngle(d,.18*sin(4*t+phase))
      const out=vector().crossVectors(wide,d)
      const pressure=(.018+.982*pow(Math.max(0,sin(PI*t)),.46))*(1.11-.22*t)
      frames.push({c,wide,out,pressure})
    }
    const tint=brown.clone().multiplyScalar(level*(.92+.16*cos(phase)))
    grid(steps,cols,(t,u,i)=>{
      const {c,wide,out,pressure}=frames[i]
      const a=tau*u
      const wave=cos(5*a+t*1.23+phase)
      const radius=pressure*(1+.051*wave)
      const xyz=c.clone().addScaledVector(wide,width*radius*cos(a))
        .addScaledVector(out,depth*radius*sin(a))
      const stripe=.79+.18*wave+.09*sin(2*a+phase)+.16*sin(PI*t)
      return [xyz,tint,stripe*(.77+.23*pressure)]
    },true)
    // Narrow, curved ridge ribbons follow the same transverse frame and taper.
    // A small light/dark pair gives a strand edge instead of a painted line.
    if(width>12){
      for(const h of [1.2,1.93]){
        grid(steps,2,(t,q,i)=>{
          const {c,wide,out,pressure}=frames[i]
          const a=h+.20*sin(3*t+phase)+(.051*q-.025)
          const r=pressure*(1.037+.051*cos(5*a+t*1.23+phase)+.024*sin(PI*q))
          return [c.clone().addScaledVector(wide,width*r*cos(a))
            .addScaledVector(out,depth*r*sin(a)),q===0?base:sheen,
            .46+.34*sin(PI*t)**2]
        })
      }
    }
  }

  // The three player styles retain their original control curves. The
  // citizen cuts share only the construction tools and the head fit.
  if(style!=='E'&&style!=='F'&&style!=='G'){
    citizenLocks(style,lock,grid,brown)
    return mesh('Hair-'+style)
  }

  // Crown laid in a fan towards the occiput, curving into the nape.
  for(const s of sides){
    for(let i=0;i<7;i++){
      const f=(i+.46)/7,a=f*1.53
      const x=sin(a),z=cos(a),dx=s*x,drift=sin(3*i+s)
      const back=[
        [s*9,278,15],[dx*79,273-5*f,z*92+4],
        [dx*135,233,z*139+6],[dx*163,164+8*drift,z*163+5]
      ]
      if(long){
        back.push([dx*157,80,z*161+33],[dx*171,4,z*145+47],
          [dx*159,-56,z*149+41],[dx*174,-102+drift*8,z*138+46],
          [dx*155,-133+11*drift,z*100+47],[dx*136,-119,z*82+44])
        lock(back,32+4*drift,21,1,22)
      }else{
        back.push([dx*148,97+16*drift,z*156+22],
          [dx*140,50+drift*10,z*117+37],
          [dx*97,-38+f*74+drift*7,z*65+39])
        if(cap){
          const short=back.slice(3)
          short[0]=[dx*140,158,z*137+8]
          short[1]=[dx*145,92+8*drift,z*146+18]
          lock(short,27,15,.85,12)
        }else lock(back,31,20,1,19)
      }
    }
  }

  for(const s of sides){
    const mirror=path=>path.map(([x,y,z])=>[x*s,y,z])
    if(long){
      // A broad swept fringe on each side of a near-centre part, over the ear.
      for(let i=0;i<5;i++){
        const z=-48+21*i
        lock(mirror([[0,277,z],[27,296-i,z-5],[68,286-i,z-16],
          [110,248,z-17],[150,188,z-8],[156,148,z+4]]),
          17,16,1.03+.055*cos(i),17)
      }
      lock(mirror([[1,275,-42],[52,273,-83],[97,233,-105],[133,179,-98],
        [153,145,-54],[162,132,0],[166,111,54],[149,67,113],[110,32,136]]),28,18,1.07)
      lock(mirror([[5,284,-43],[62,278,-77],[126,234,-68],[163,167,-35],
        [170,146,24],[148,97,103],[97,41,151],[76,-17,167]]),21,17,.97)
      lock(mirror([[13,265,-88],[62,234,-133],[92,195,-123],[139,141,-93],
        [165,112,-34],[150,111,26]]),13,9,1.12)
      // Distinct low locks tuck inward at the tips just above the shoulders.
      lock(mirror([[109,209,-55],[143,130,-47],[145,91,24],[134,-8,30],
        [155,-79,36],[136,-121,18],[96,-112,25]]),24,23,.90)
      lock(mirror([[141,168,18],[159,94,43],[166,25,32],[185,-60,24],
        [172,-102,-2],[157,-109,-15]]),20,16,1.08)
      lock(mirror([[94,215,-87],[128,156,-99],[169,110,-66],[196,44,-42],
        [202,3,-45],[190,-23,-58],[165,-39,-62]]),6.8,5,1.15,23,10)
      lock(mirror([[111,204,-92],[146,137,-97],[156,89,-79],
        [145,64,-70],[168,24,-62]]),5.1,4,.98,16,9)
      lock(mirror([[133,114,66],[162,43,73],[179,-11,61],
        [191,-72,52],[172,-107,24],[145,-94,4]]),7,5,1.18,19,10)
    }else if(cap){
      // Short swept temples, with the ear and cap adjuster visible.
      lock(mirror([[29,220,-103],[96,205,-121],[128,167,-89],[147,122,-54],
        [137,68,-47]]),19,12,1)
      lock(mirror([[35,217,-125],[108,188,-119],[152,162,-84],
        [167,130,-43],[166,93,-38]]),16,11,1.04)
      lock(mirror([[94,161,81],[125,106,87],[137,76,52],
        [131,21,56],[103,5,65]]),18,14,.94)
      lock(mirror([[122,174,-3],[154,142,11],[154,107,45],[168,75,63]]),12,7,1.08)
    }else{
      // Offset and asymmetric curtain waves. Both sides roll away from the
      // forehead, then return over the temples, with flicks at the free ends.
      const root=-18*s, lift=s>0?11:0
      lock(mirror([[root,255,-88],[root+23,288+lift,-101],[74,280+lift,-136],
        [100,232,-145],[124,196,-123],[154,176,-79],[169,202,-53]]),28,23,1.10,21)
      lock(mirror([[root,258,-58],[root+25,302+lift,-62],[79,292+lift,-96],
        [122,241,-112],[165,213,-71],[191,220,-26]]),26,21,1.07,21)
      lock(mirror([[root,247,-103],[root+25,267+lift,-134],[67,234,-158],
        [76,182,-156],[112,166,-125],[143,177,-85]]),17,14,1.06,19)
      lock(mirror([[root,261,-111],[root+32,258,-146],[64,210,-151],
        [64,181,-154],[80,155,-144]]),6,4,1.2,15,10)
      lock(mirror([[root,267,-42],[root+49,305+lift,-22],[97,273,-13],
        [147,241,-37],[173,202,11],[157,141,36]]),31,19,1)
      lock(mirror([[91,226,-111],[132,197,-106],[154,146,-74],
        [143,109,-55],[135,67,-56]]),21,17,.9)
      lock(mirror([[111,242,-81],[147,213,-65],[177,184,-32],
        [181,136,-5],[164,97,18]]),26,22,1.07)
      lock(mirror([[121,240,-39],[161,210,-48],[196,177,-17],
        [194,137,8],[166,121,25]]),10,8,1.2)
      lock(mirror([[62,293,6],[101,271,63],[146,239,73],
        [175,172,59],[161,112,73],[132,73,110]]),22,19,.96)
      lock(mirror([[116,242,55],[164,196,53],[156,136,91],
        [134,76,116],[134,33,87]]),19,15,1.07)
    }
  }
  if(long){
    // Wispy centre bangs, spaced to leave individual brow arches readable.
    for(const [x,end,h] of [[-44,-83,154],[-27,-47,159],[-14,-25,169],[4,20,156],[18,47,161],[38,93,153]]){
      const bend=x<0?-1:1
      lock([[2,279,-49],[x*.54,258,-106],[x,221,-144+abs(x)*.24],
        [x+bend,183,-157+abs(x)*.24],[end,h,-155+abs(end)*.31]],abs(x)>35?11:6,5,1.13,16,10)
    }
  }
  if(cap){
    lock([[-86,179,-111],[-50,200,-148],[-26,164,-159],[2,149,-154],[28,160,-146]],10,7,1.04)
    lock([[-79,206,-114],[-19,193,-146],[56,177,-141],[112,186,-112]],14,9)
    lock([[-48,214,-104],[37,203,-137],[93,187,-131],[142,183,-88]],12,9,1.07)
  }
  return mesh('Hair-'+style)
}

function baseball(){
  const {grid,mesh}=batch(.86)
  const twill=new T.Color(0x31344e),edge=new T.Color(0x25283c)
  const thread=new T.Color(0x464a67),metal=new T.Color(0x958575)
  const lining=new T.Color(0x1b1c2e)
  function dome(t,a,gap=0){
    const back=abs(Math.atan2(sin(a-PI),cos(a-PI)))
    const notch=59*Math.sqrt(Math.max(0,1-(back/.39)**2))
    const rim=137+69*pow(Math.max(0,cos(a)),2.8)+notch
    const b=.001+1.569*t
    const r=sin(b)*(1+.016*cos(6*a)*sin(PI*t))+.0001
    return vector((172*r+gap)*sin(a),rim+(332-rim)*cos(b)+gap*cos(b),
      4-(179*r+gap)*cos(a))
  }
  grid(24,144,(t,u)=>[dome(t,-tau*u),twill,
    .95+.03*sin(u*tau*47)+.045*cos(u*tau*6)+.03*sin(t*126+u*245)
  ],true)
  for(let j=0;j<6;j++){
    const a=j*PI/3
    // Double-stitched panels and embroidered ventilation eyelets.
    for(const d of [-1,1]){
      grid(23,1,(t,u)=>[dome(.064+t*.934,a+d*(.012+u*.007),.85),thread])
    }
    const middle=a+PI/6
    grid(3,12,(t,u)=>{
      const r=1.6+2.75*t
      return [dome(.478+r*sin(tau*u)/215,middle+r*cos(tau*u)/127,1.2),t<.5?lining:thread]
    },true)
  }
  grid(5,144,(t,u)=>{
    const pt=dome(1,-tau*u,sin(PI*t)*.84)
    pt.y+=t*7.5
    return [pt,t<.15?thread:edge]
  },true)
  grid(6,22,(t,u)=>{
    const a=(t-.5)*PI*.96
    return [vector(10*cos(a)*sin(tau*u),332+5*sin(a),4+10*cos(a)*cos(tau*u)),edge]
  },true)
  // A gently cambered, bound brim. Centre is higher than both lateral corners.
  function bill(t,u,depth=0){
    const a=1.025*(2*t-1),k=Math.abs(sin(a))
    const inner=-157*cos(a)+4
    const outer=-288*cos(a)+3+34*k*k
    return vector((165+14*u)*sin(a),207-47*k*k+13*u-6*u*u+depth,inner+(outer-inner)*u)
  }
  grid(48,10,(t,u)=>[bill(t,u),twill,1+.02*cos(58*t)])
  grid(48,7,(t,u)=>[bill(1-t,u,-8),lining])
  grid(48,3,(t,u)=>[bill(t,1,-8*u),edge])
  for(const s of [0,1])grid(10,2,(t,u)=>[bill(s,t,-8*u),edge])
  for(const band of [.81,.91]){
    grid(48,1,(t,u)=>[bill(t,band+.011*u,.4),thread])
  }
  // Rear opening and a dark, adjustable strap with a metal buckle.
  function tape(x,y,d){
    return vector(x,y,4+181*Math.sqrt(1-(x/173)**2)+d)
  }
  grid(32,4,(t,u)=>[tape(87-174*t,134+21*u,sin(PI*u)*2),edge])
  for(const y of [137,151])grid(32,1,(t,u)=>[tape(85-170*t,y+u,2.3),thread])
  for(const x of [-34,-2])grid(3,2,(t,u)=>[tape(x-3*t,131+27*u,4+sin(PI*t)),metal])
  for(const y of [131,155])grid(8,2,(t,u)=>[tape(-2-35*t,y+u*3,4+sin(PI*u)),metal])
  return mesh('Cap-G')
}

// The reference profiles are immutable after creation. Each new actor only
// gets a scene object; the style's geometry and material remain shared.
export function hair(group,style){
  if(!['E','F','G'].includes(style))throw Error('Unknown hair style '+style)
  const pivot=group.getObjectByName('Head')
  if(!pivot)throw Error('Missing Walker Head joint')
  const root=hairGroup(style)
  pivot.add(root)
  return root
}

function hairGroup(style){
  if(!styles.has(style)){
    const pieces=[locks(style)]
    if(style==='G')pieces.push(baseball())
    if(style==='Beanie')pieces.push(beanie())
    styles.set(style,pieces)
  }
  const root=new T.Group()
  root.name='HairStyle-'+style
  for(const part of styles.get(style))root.add(part.clone())
  return root
}

const cuts=['E','F','G','Bob','Pony','Crop','Bun','Beanie','Curls']
export const hairCount=cuts.length

// Local head space only. The citizen renderer can tint or merge the returned
// instance without adding a second copy of the Walker skeleton.
export function citizenHair(index){
  if(!Number.isInteger(index)||index<0||index>=hairCount)throw RangeError('Invalid citizen hair index')
  return hairGroup(cuts[index])
}

function citizenLocks(style,lock,grid,brown){
  const bob=style==='Bob',pony=style==='Pony',bun=style==='Bun'
  const knit=style==='Beanie',crop=style==='Crop'
  // Shorter cuts have a narrow, tapered edge behind the ears. Taller locks
  // carry the direction of the part down into the nape.
  if(crop||knit){
    for(let j=-7;j<=7;j++){
      const a=j*.222,x=sin(a),z=cos(a)
      lock([[128*x,188,124*z],[152*x,117,146*z+9],
        [139*x,56+8*sin(j),126*z+18],
        [111*x,-34+66*abs(x)**3+6*cos(j*5),89*z+25]],
        knit?24:20,knit?15:10,.82,10,10)
    }
  }

  if(bob){
    // Blunt graduation following the jaw. The back turns inward and the
    // two front corners continue lower, with a narrower return strand.
    grid(16,54,(t,u)=>{
      const a=(u-.5)*3.99,r=151+14*sin(PI*t)-15*t**7
      const wave=1+.009*cos(33*a+2*t)
      return [vector(r*wave*sin(a),149-(194+26*abs(sin(a)))*t,13+r*wave*cos(a)),
        brown,.60+.11*cos(a*46+1.1*t)]
    })
    for(let j=-11;j<=11;j++){
      const a=j*.18,x=sin(a),z=cos(a),low=-43-28*abs(x)**3+4*cos(j*7)
      lock([[22,279,-25],[76*x+15,278,87*z],[139*x,220,145*z],
        [166*x,128,169*z+8],[171*x,30,175*z+8],[163*x,low,154*z+10],
        [141*x,low+14,133*z+3]],24,16,1+.09*sin(j),17,12)
    }
    for(let j=0;j<5;j++){
      const x=45-j*22
      lock([[39,268,-48],[x+16,272,-100],[x,229,-140],
        [x-29,195,-142],[x-50,173+j*7,-124+j*9]],17,10,1.03,14,12)
    }
    for(const s of sides){
      lock([[39,276,-16],[92*s,253,-75],[135*s,156,-90],[150*s,45,-85],
        [143*s,-43,-75],[131*s,-83,-59]],19,12,1.06,18,12)
      lock([[24,269,-65],[112*s,222,-100],[135*s,114,-97],
        [154*s,34,-87],[150*s,-51,-73]],6,4,1.12,16,8)
    }
    return
  }

  if(pony||bun){
    // Hair converges on the actual tie. A high knot has a higher axis and
    // a shorter back comb than the loose ponytail.
    const y=bun?249:185,z=bun?98:153
    for(const s of sides){
      for(let i=0;i<8;i++){
        const t=i/7
        lock([[s*13,243,-87],[s*(31+81*t),292-116*t,-64-24*t],
          [s*(42+107*t),293-161*t,7],[s*(30+103*t),268-153*t,92],
          [s*(25+40*t),y+21-52*t,z+8],[s*7,y,z+6]],22,13,1+.09*cos(i*5),14,12)
      }
      for(let i=0;i<3;i++){
        const a=.29+i*.36
        lock([[s*88*sin(a),3,82*cos(a)],[s*141*sin(a),63,136*cos(a)+14],
          [s*135*sin(a),140,143*cos(a)+24],[s*30,y-10,z+12],[0,y,z]],23,12,.91,13,10)
      }
      lock([[s*59,238,-86],[s*121,177,-115],[s*133,112,-89],
        [s*148,63,-82],[s*140,35,-66]],6,4,1.15,16,9)
    }
    if(pony){
      const elastic=new T.Color(0x341d2f)
      grid(7,28,(t,u)=>{
        const r=32+2*cos(t*4*PI)
        return [vector(r*sin(u*tau),y+r*cos(u*tau),z+6+t*21),elastic]
      },true)
      for(let i=0;i<10;i++){
        const a=tau*i/10,x=cos(a),v=sin(a),tip=-125+12*cos(3*a)
        lock([[x*14,y+v*15,z+14],[31*x,196+25*v,208],
          [45*x+8,132+31*v,224],[48*x+18,33,198+40*v],
          [39*x+7,-46,217+32*v],[23*x-9,tip+27,201+26*v],
          [x*11-21,tip,170+19*v]],24,18,1+.1*x,18,12)
      }
      for(let i=-2;i<=2;i++){
        lock([[5,281,-42],[15*i,252,-103],[i*25+9,218,-145],
          [i*27+14,181,-151+5*abs(i)],[i*28,163+abs(i)*4,-154+6*abs(i)]],
          10,7,1.07,13,10)
      }
    }else{
      // Several overlapping coils, with a shallow depression in the top.
      for(let j=0;j<10;j++){
        const path=[]
        for(let i=0;i<=8;i++){
          const t=i/8,a=tau*j/10+3.18*t,r=24+38*sin(PI*t)
          path.push([r*sin(a),218+105*t,112+r*cos(a)])
        }
        lock(path,26,19,1+.09*sin(j),17,12)
      }
      lock([[-39,211,108],[-64,258,103],[0,332,110],[55,283,121],[32,258,142]],
        23,17,1.07,17,12)
      lock([[35,259,-59],[3,255,-117],[-61,218,-138],[-124,185,-111],
        [-143,135,-52]],18,11,1.06,15,12)
    }
    return
  }

  if(crop){
    // Closely clipped sides and a row of longer, brushed-up front tips.
    for(let j=-6;j<=6;j++){
      const f=j/6,x=f*121,y=cos(1.52*f)
      lock([[x*.70,190+48*y,-97],[x,199+55*y,-99*y-34],
        [x+5,207+89*y,-57*y],[x*.91+13,211+78*y,55],
        [x*.82+18,177+44*y,108]],15,12,.96,13,12)
      lock([[x*.8,186+38*y,-110],[x,207+41*y,-111*y-27],
        [x+7,211+61*y,-109*y],[x+26,222+82*y,-72*y]],12,8,1.11,11,10)
    }
    for(const s of sides){
      lock([[116*s,192,-50],[139*s,138,-71],[142*s,80,-51]],14,9,.84,11,10)
    }
    return
  }
  if(knit){
    for(const s of sides){
      lock([[92*s,167,-79],[128*s,133,-99],[144*s,78,-56],
        [161*s,8,-34],[145*s,-18,2]],15,9,1.03,16,12)
      lock([[109*s,139,60],[158*s,102,37],[160*s,63,56],[170*s,24,29],
        [155*s,-5,-2]],22,14,.97,15,12)
    }
    for(let j=-3;j<=3;j++){
      lock([[22*j,213,-86],[25*j,194,-137+5*abs(j)],
        [30*j-14,177,-142+7*abs(j)],[32*j-26,151+5*abs(j),-145+9*abs(j)]],
        12,8,1.09,12,10)
    }
    return
  }

  // A staggered field of small ringlets follows the skull. Each spiral is
  // drawn around its own tilted radial axis, leaving the eyes and ears clear.
  for(let row=0;row<5;row++){
    const n=[6,11,15,14,9][row]
    for(let j=0;j<n;j++){
      const a=row<3?(j+.4*row)*tau/n:1.46+(j+.5)*(tau-2.92)/n
      const v=.25+row*.393+.045*cos(7*a)
      const axis=vector(sin(v)*sin(a),cos(v),-sin(v)*cos(a))
      const right=vector(cos(a),0,sin(a)),up=right.clone().cross(axis)
      const path=[]
      for(let k=0;k<=7;k++){
        const t=k/7,turn=6.5*t+j,falloff=sin(t*PI)
        const radius=(20+3*cos(j))*falloff
        const p=axis.clone().multiplyScalar(141+37*falloff+6*cos(a*7))
          .addScaledVector(right,radius*cos(turn))
          .addScaledVector(up,radius*sin(turn))
        p.y+=125+10*cos(v)
        path.push(p.toArray())
      }
      lock(path,18,15,.95+.16*cos(j),10,10)
    }
  }
  // Narrow the last wave into the nape, keeping the upper coils clear of
  // the collar even when the parent head joint nods.
  for(let i=-4;i<=4;i++){
    const a=i*.27,x=sin(a),z=cos(a)
    lock([[142*x,115,133*z],[163*x+9,86,167*z],
      [136*x-5,48,151*z],[126*x+8,15,109*z],
      [102*x,-24+41*abs(x)**3,82*z+12]],20,14,.94,11,10)
  }
}

function beanie(){
  const {grid,mesh}=batch(.93)
  const yarn=new T.Color(0x92704f)
  const rib=(a,t)=>cos(54*a+.51*sin(t*5.5))
  const rim=a=>143+56*pow(Math.max(0,cos(a)),2)
  grid(17,162,(t,u)=>{
    const a=-tau*u,b=.002+1.566*t
    const v=rib(a,t),r=(175+2*v)*sin(b)**.83
    return [vector(r*sin(a)+13*cos(b),rim(a)+(342-rim(a))*cos(b),17*cos(b)-r*cos(a)),
      yarn,.88+.14*v+.04*cos(6*a+t)]
  },true)
  grid(9,162,(t,u)=>{
    const a=tau*u,v=rib(a,t)
    const r=170+13*pow(sin(PI*t),.34)+2.3*v
    return [vector(r*sin(a),rim(a)-4+46*t,-r*cos(a)),yarn,.81+.153*v+.06*cos(t*PI*8)]
  },true)
  return mesh('Hat-Beanie')
}
