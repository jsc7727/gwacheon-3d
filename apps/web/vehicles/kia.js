// Original, compact traffic models in the map's collision envelopes. The
// dimensions, folds, grille cells and lamp shapes are visual approximations.
// Kia K5: swept roof, horizontal / vertical daytime and rear light signatures.
// https://www.kia.com/kr/vehicles/k5/features
// https://cpo.kia.com/news/detail/?id=69
// Sorento: upright radiator, vertical lamps, quarter window and skid plates.
// https://www.kia.com/kr/vehicles/sorento/features
// No manufacturer artwork, badges, textures, scans or vehicle data included.
export function kia(body,kind){
  const {face,shell,box,geometry}=body
  const suv=kind===1,W=suv?.9:.881,L=suv?2.30:2.27
  const belt=suv?1.025:.892,roof=suv?1.69:1.45
  const tyre=suv?.35:.318,r=tyre+.054,side=W-.047,end=L-.054
  const glass=0x365369,head=0xe6f4ff,tail=0xb93332
  const black=0x141a20,rubber=0x292f34,steel=0x505960,chrome=0xb4c1c9,seal=0x222a30
  const mix=(a,b,t)=>a+(b-a)*t
  const interpolate=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t))

  // Longitudinal stations wrap each wheel on a measured-radius arc. The
  // outer arch skin, turned lip and dark liner use the same curved edge.
  const floor=suv?.201:.162
  const sections=[[-end,floor],[-end+.075,floor],[-end+.196,floor]]
  for(const z of [-1.38,1.38]){
    sections.push([z-r-.048,floor],[z-r-.008,floor])
    for(let i=0;i<=14;i++){
      const t=Math.PI*i/14
      sections.push([z-r*Math.cos(t),tyre+r*Math.sin(t)])
    }
    sections.push([z+r+.008,floor],[z+r+.048,floor])
    if(z<0)sections.push([-.79,floor],[-.18,floor],[.38,floor],[.76,floor])
  }
  sections.push([end-.196,floor],[end-.075,floor],[end,floor])
  const baseWidth=z=>side-.003-Math.max(0,Math.abs(z)-end+.25)**2*1.62
  const shoulder=z=>belt-(suv?.067:.116)*Math.max(0,(z-1.19)/(end-1.19))**1.55
    -(suv?.035:.051)*Math.max(0,(-z-1.5)/(end-1.5))
  function contour(z,lo){
    const w=baseWidth(z),y=shoulder(z)
    const sill=Math.min(lo+.047,y-.124)
    const half=[
      [w-.094,lo,z],[w-.026,lo,z],[w-.012,sill,z],
      [w-.024,mix(sill,y-.085,.28),z],[w-.009,mix(sill,y-.085,.76),z],
      [w,y-.085,z],[w-.006,y-.061,z],[w-.026,y-.029,z],[w-.064,y-.011,z],
      [w*.79,y-.003,z],[w*.74,y+.006,z],[w*.61,y+.013,z]
    ]
    return [...half,...half.slice().reverse().map(([x,y,z])=>[-x,y,z])]
  }
  const rings=sections.map(([z,y])=>contour(z,y))
  for(let i=1;i<rings.length;i++){
    const a=rings[i-1],b=rings[i]
    const arch=sections[i-1][1]>floor||sections[i][1]>floor
    for(let j=0;j<a.length;j++){
      const next=(j+1)%a.length,level=Math.min(j,a.length-2-j)
      const c=level<1?black:level===1&&(arch||suv)?rubber:null
      face(c,[a[j],a[next],b[next],b[j]])
    }
  }
  for(const s of [-1,1]){
    const cap=s>0?rings.at(-1):rings[0].slice().reverse()
    for(let q=0;q<cap.length;q++)face(null,[[0,belt*.58,s*end],cap[q],cap[(q+1)%cap.length]])
    for(const z of [-1.38,1.38]){
      // Backing plate inside the arch, behind the shared rolling wheel.
      box(black,s*(W-.235),tyre+.025,z,.048,tyre*1.17,.76)
      const arch=[]
      for(let i=0;i<=16;i++){
        const a=i*Math.PI/16
        arch.push([r,r+.018,r+.042].map((radius,k)=>
          [s*(side-[.016,0,.011][k]),tyre+radius*Math.sin(a),z-radius*Math.cos(a)]))
      }
      for(let j=1;j<arch.length;j++)for(let k=0;k<2;k++){
        const q=[arch[j-1][k],arch[j][k],arch[j][k+1],arch[j-1][k+1]]
        face(suv?rubber:null,s>0?q.reverse():q)
      }
    }
  }

  // Rounded glazing perimeter. Rake and side-window taper are different
  // on the fastback and the long third-row roof. Pillars are part of the
  // shell so daylight cannot leak through between the windscreen and posts.
  const lowRear=suv?-2.086:-1.746,lowFront=suv?1.225:1.226
  const highRear=suv?-1.799:-.87,highFront=suv?.55:.394
  const baseY=belt+.008,topY=roof-(suv?.112:.072)
  function cabin(y,w,rear,front){
    const x=w-.119
    return [[-x,y,front],[x,y,front],[w-.054,y,front-.024],[w,y,front-.121],
      [w,y,rear+.135],[w-.056,y,rear+.029],[x,y,rear],[-x,y,rear],
      [-w+.056,y,rear+.029],[-w,y,rear+.135],[-w,y,front-.121],[-w+.054,y,front-.024]]
  }
  const sill=cabin(baseY,W-.131,lowRear,lowFront)
  const eaves=cabin(topY,W-(suv?.179:.218),highRear,highFront)
  const bottom=sill.map(([x,,z])=>[x,belt-.04,z])
  shell(null,bottom,sill)
  const profile=t=>sill.map((a,i)=>interpolate(a,eaves[i],t))
  const lower=profile(.045),upper=profile(.956)
  shell(seal,sill,lower)
  for(let i=0;i<12;i++){
    const j=(i+1)%12
    const c=[0,3,6,9].includes(i)?glass:[1,5,7,11].includes(i)?seal:null
    face(c,[lower[i],lower[j],upper[j],upper[i]])
  }
  shell(black,upper,eaves)
  const capY=roof-(suv?.043:0)
  const lip=cabin(mix(topY,capY,.65),W-(suv?.20:.241),highRear+.028,highFront-.029)
  const crown=cabin(capY,W-(suv?.269:.316),highRear+.123,highFront-.119)
  shell(null,eaves,lip)
  shell(null,lip,crown)
  face(null,crown)
  if(suv){
    for(const s of [-1,1])box(steel,s*.535,roof-.023,-.61,.051,.046,2.126)
    box(null,0,topY-.008,-1.876,1.30,.059,.209)
    box(rubber,0,topY-.044,-1.906,1.20,.019,.108)
  }
  // Punched panel seams. Follow the actual side profile instead of drawing
  // strokes on an unrelated flat rectangle.
  for(const s of [-1,1]){
    const outward=(c,pts)=>face(c,s>0?pts:pts.slice().reverse())
    const windowPoint=(t,z)=>[s*(mix(sill[3][0],eaves[3][0],t)+.005),mix(baseY,topY,t),z]
    function post(lo,hi,d,c){
      outward(c,[windowPoint(.03,lo+d),windowPoint(.03,lo-d),windowPoint(.978,hi-d),windowPoint(.978,hi+d)])
    }
    post(-.108,-.159,.065,black)
    post(-.108,-.159,.009,steel)
    if(suv)post(-1.106,-1.088,.072,null)
    else post(-1.299,-.707,.026,seal)
    const tip=lowFront-.132
    outward(black,[windowPoint(.043,tip),windowPoint(.043,tip-.224),windowPoint(.28,tip-.225)])
    box(chrome,s*(sill[3][0]+.005),baseY+.013,(lowFront+lowRear)*.5,.012,.012,lowFront-lowRear-.26)
    for(const z of [-.954,-.106,.93]){
      const a=contour(z-.006,floor),b=contour(z+.006,floor)
      const pt=([x,y,z])=>[s*(x+.0028),y,z]
      for(let i=2;i<9;i++)outward(steel,[pt(b[i]),pt(a[i]),pt(a[i+1]),pt(b[i+1])])
    }
    box(suv?rubber:null,s*(side-.027),floor+.046,0,.047,.081,1.921)
    box(suv?chrome:steel,s*(side-.005),floor+.064,0,.008,.014,1.88)
    for(const z of [-.822,.067]){
      box(steel,s*(side-.012),belt-.133,z,.014,.047,.185)
      box(null,s*(side-.008),belt-.124,z,.016,.031,.161)
    }
    const mirrorX=W-.075
    box(seal,s*(W-.136),baseY+.091,.865,.147,.051,.079)
    box(black,s*mirrorX,baseY+.106,.816,.189,.108,.144)
    box(null,s*mirrorX,baseY+.128,.837,.198,.074,.116)
    box(glass,s*mirrorX,baseY+.106,.741,.166,.079,.012)
    box(chrome,s*mirrorX,baseY+.107,.897,.174,.012,.007)
  }

  // End panels use convex facets in the image plane and several shallow
  // depth steps. The lamp strips remain within the original optics range.
  function fascia(s,c,z,pts){
    const q=pts.map(([x,y])=>[x,y,s*(L-z)])
    const winding=q.reduce((v,[x,y],i)=>v+x*q[(i+1)%q.length][1]-y*q[(i+1)%q.length][0],0)
    face(c,s*winding>0?q:q.reverse())
  }
  function stroke(s,c,z,points,t){
    for(let j=1;j<points.length;j++){
      const [x,y]=points[j-1],[u,v]=points[j]
      const a=t*.5/Math.hypot(u-x,v-y),p=(v-y)*a,q=(x-u)*a
      fascia(s,c,z,[[x+p,y+q],[u+p,v+q],[u-p,v-q],[x-p,y-q]])
    }
  }
  const a=suv?.457:.512,lo=suv?.457:.493,hi=suv?.872:.698
  fascia(1,black,.041,[[-a+.068,lo],[a-.068,lo],[a,hi],[-a,hi]])
  for(const s of [-1,1]){
    const path=[[0,hi-.052],[s*a*.41,hi-.052],[s*a*.81,hi],[s*a,hi],[s*(a-.068),lo],[0,lo]]
    stroke(1,suv?steel:chrome,.017,path,.023)
    for(let i=0;i<10;i++)for(let j=0;j<(suv?5:2);j++){
      const x=s*(i+.53)*(a-.094)/10,y=lo+.027+j*(hi-lo-.065)/(suv?5:2)
      fascia(1,j%2?0x444c55:0x505963,.028,[[x-.017,y],[x,y+.013],[x+.017,y],[x,y-.005]])
    }
    const motif=points=>points.map(([x,y])=>[s*x,y])
    if(suv){
      fascia(1,black,.036,motif([[.452,.865],[.663,.904],[.711,.816],[.677,.465],[.5,.514]]))
      for(let j=0;j<3;j++)box(head,s*.593,.572+.086*j,L-.028,.114,.057,.019)
      stroke(1,head,.009,motif([[.335,.861],[.649,.873],[.676,.822],[.658,.523],[.622,.492]]),.027)
      fascia(-1,black,.035,motif([[.429,.967],[.712,.959],[.678,.545],[.473,.582]]))
      for(const x of [.514,.632])stroke(-1,tail,.012,motif([[x-.032,.927],[x,.902],[x,.619],[x-.034,.592]]),.047)
      stroke(-1,tail,.011,motif([[.475,.93],[.676,.93]]),.022)
    }else{
      fascia(1,black,.038,motif([[.396,.666],[.684,.727],[.715,.604],[.534,.531]]))
      for(let j=0;j<3;j++)box(head,s*(.502+.061*j),.621+.012*j,L-.027,.045,.047,.019)
      stroke(1,head,.012,motif([[.345,.67],[.656,.711],[.713,.694],[.662,.641],[.696,.516],[.61,.444]]),.025)
      fascia(-1,black,.037,motif([[0,.811],[.704,.811],[.682,.709],[0,.735]]))
      stroke(-1,tail,.015,motif([[0,.777],[.59,.777],[.684,.794],[.667,.637],[.614,.608]]),.031)
      for(let j=0;j<9;j++)box(tail,s*(.058+.051*j),.746,-L+.02,.03,.018,.013)
    }
    fascia(1,black,.042,motif([[.464,.248],[.687,.251],[.691,.462],[.608,.435]]))
    stroke(1,steel,.026,motif([[.487,.263],[.644,.322],[.673,.427]]),.019)
    box(tail,s*.584,.316,-L+.032,.164,.035,.017)
  }
  for(const s of [-1,1]){
    box(black,0,.278,s*(L-.042),1.014,.109,.031)
    box(suv?chrome:steel,0,.216,s*(L-.032),1.221,.025,.042)
    box(black,0,.428,s*(L-.031),.446,.125,.043)
    box(0xe0e5e4,0,.428,s*(L-.008),.411,.094,.016)
  }
  for(let j=0;j<3;j++)box(steel,0,.252+j*.029,L-.022,.839,.009,.014)
  return geometry()
}
