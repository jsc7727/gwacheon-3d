import * as T from 'three'

// Head local frame: metres, +Y up, eyes towards -Z. Skin, eyes and
// catchlights share their buffers and materials across walkers of each style.
const profiles={
  E:{cheek:.010,chin:.039,eye:.109,gap:.054,width:.024,height:.017,brow:.0068,
    smile:.045,rise:.009,asym:.0015,blush:.40,nose:.019,iris:0x49322c},
  F:{cheek:.011,chin:.081,eye:.108,gap:.053,width:.025,height:.0185,brow:.0042,
    smile:.043,rise:.010,asym:-.0005,blush:.55,nose:.016,iris:0x51362b},
  G:{cheek:.008,chin:.052,eye:.111,gap:.052,width:.024,height:.0168,brow:.0059,
    smile:.046,rise:.013,asym:-.0022,blush:.43,nose:.018,iris:0x392b28}
}
const materials=[
  new T.MeshStandardMaterial({vertexColors:true,roughness:.78}),
  new T.MeshStandardMaterial({vertexColors:true,roughness:.29}),
  new T.MeshStandardMaterial({vertexColors:true,roughness:.24,emissive:0xfff4e0,emissiveIntensity:.48})
]
const cache=new Map()
const tau=2*Math.PI
const smooth=T.MathUtils.smoothstep
const bell=(x,y)=>Math.exp(-x*x-y*y)
const skin=new T.Color(0xf3bc94),rose=new T.Color(0xf48375)
const warmth=new T.Color(0xd77960),shadow=new T.Color(0x8f5140)
const crease=new T.Color(0x792f25),lid=new T.Color(0x3e2422),brow=new T.Color(0x49302b)
const pupil=new T.Color(0x211b1c),ring=new T.Color(0x322124),amber=new T.Color(0xa96e46)
const white=new T.Color(0xfff1dc),glint=new T.Color(0xfffbf4)

function surface(){
  const vertices=[],colors=[],index=[]
  function add(x,y,z,c){
    vertices.push(x,y,z)
    colors.push(c.r,c.g,c.b)
    return vertices.length/3-1
  }
  function join(a,b,flip=false){
    const n=Math.max(a.length,b.length)
    for(let j=0;j<n;j++){
      const k=(j+1)%n,i=flip?k:j,l=flip?j:k
      if(a.length>1)index.push(a[i],b[i%b.length],a[l])
      if(b.length>1)index.push(a[l%a.length],b[i],b[l])
    }
  }
  // Concentric rings with a single central vertex. Front normals point -Z.
  function oval(n,levels,sample,flip=false){
    let prev=[sample(0,0,0)]
    for(const t of levels){
      const row=Array.from({length:n},(_,i)=>sample(t*Math.cos(i*tau/n),t*Math.sin(i*tau/n),t))
      join(prev,row,!flip)
      prev=row
    }
  }
  // A soft lenticular strip along an arc. The sample returns the local
  // position and colour; no camera-facing decals or texture lookups.
  function strip(n,fn,flip=false){
    let prev
    for(let i=0;i<=n;i++){
      const next=[-1,-.50,0,.50,1].map(v=>fn(i/n,v))
      if(prev)for(let j=0;j<4;j++){
        const a=flip?next:prev,b=flip?prev:next
        index.push(a[j],a[j+1],b[j],b[j],a[j+1],b[j+1])
      }
      prev=next
    }
  }
  function finish(){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
    g.setAttribute('color',new T.Float32BufferAttribute(colors,3))
    g.setIndex(index)
    g.computeVertexNormals()
    g.computeBoundingBox()
    return g
  }
  return {add,join,oval,strip,finish}
}

function sculpt(style){
  const p=profiles[style],f=style==='F'
  const face=surface(),eye=surface(),spark=surface()
  const tint=new T.Color(),iris=new T.Color(p.iris)
  const smile=x=>.031+p.rise*(x/p.smile)**2+p.asym*x/p.smile
  const drop=y=>Math.max(0,(.12-y)/.16)
  const breadth=y=>Math.sqrt(Math.max(0,1-((y-.12)/.16)**2))
  const width=y=>.15*breadth(y)*(1-p.chin*drop(y)**2)
  const centre=y=>-.073*drop(y)**2.67
  const hollow=(x,y)=>bell((Math.abs(x)-p.gap)/.034,(y-p.eye)/.021)
  const apple=(x,y)=>bell((Math.abs(x)-.077)/.039,(y-.064)/.028)
  const nose=(x,y)=>bell(x/.016,(y-.071)/.013)
  const nostril=(x,y)=>bell((Math.abs(x)-.0095)/.0042,(y-.061)/.0031)

  // A single continuous face surface. The nose and alae grow out of the
  // cheeks, so their shadows and silhouette survive steep camera angles.
  function front(x,y,cosine=Math.sqrt(Math.max(0,1-(x/width(y))**2))){
    let z=centre(y)-.148*breadth(y)*cosine
    if(cosine<=0)return z
    const a=Math.abs(x)
    const bridge=.0067*bell(x/.013,(y-.094)/.031)
    const wing=.006*bell((a-.013)/.009,(y-.066)/.008)
    const lips=.0047*bell(x/.040,(y-.029)/.013)
    const chin=.005*bell(x/.044,(y+.003)/.016)
    const dimple=.0025*bell((a-p.smile)/.008,(y-smile(x))/.009)
    const volume=bridge+p.nose*nose(x,y)+wing-.0018*nostril(x,y)+
      p.cheek*apple(x,y)-.004*hollow(x,y)+lips+chin-dimple
    return z-volume*smooth(cosine,0,.66)
  }
  function complexion(x,y,c){
    const light=smooth(c,0,.58)
    tint.copy(skin).lerp(shadow,.107*(1-smooth(y,-.035,.018)))
    if(!light)return tint
    tint.lerp(rose,light*p.blush*apple(x,y))
    tint.lerp(warmth,light*.36*nose(x,y))
    tint.lerp(shadow,light*(.52*nostril(x,y)+.117*hollow(x,y)))
    tint.lerp(rose,light*(f?.47:.29)*bell(x/.033,(y-smile(x))/.008))
    return tint
  }

  // Sample more densely near the nose, mouth and chin than under the hair.
  let last=[face.add(0,-.04,-.073,skin)]
  let y0=-.04
  for(const [end,steps] of [[-.024,6],[.049,16],[.083,15],[.167,16],[.28,13]]){
    for(let k=1;k<=steps;k++){
      const y=y0+(end-y0)*k/steps
      const row=y>.27999?[face.add(0,.28,0,skin)]:Array.from({length:96},(_,j)=>{
        const a=tau*(j/96-.5),u=a-.68*Math.sin(a),c=Math.cos(u),x=width(y)*Math.sin(u)
        return face.add(x,y,front(x,y,c),complexion(x,y,c))
      })
      face.join(last,row)
      last=row
    }
    y0=end
  }

  // Neck with just a hint of reflected warmth and occlusion below the jaw.
  last=null
  for(const [y,w,z,gain] of [[-.13,.057,.003,.95],[-.102,.054,.004,1],[-.066,.052,.002,.98],
      [-.037,.053,-.001,.89],[-.014,.056,-.005,.81],[.015,.057,-.01,.76]]){
    const row=Array.from({length:28},(_,i)=>{
      const a=i*tau/28,c=Math.cos(a)
      return face.add(w*Math.sin(a),y,z-w*.94*c,tint.copy(skin).multiplyScalar(gain))
    })
    if(last)face.join(last,row)
    last=row
  }
  for(const sign of [-1,1]){
    // Rolled helix around a recessed concha. The lobe narrows at the base.
    function ear(u,v,depression,c){
      const dx=.036*u*(.92+.13*v)+.004*v
      return face.add(sign*(.142+.89*dx+.456*depression),.075+.043*v,
        -.006+.456*dx-.89*depression,c)
    }
    const radial=[.16,.32,.45,.55,.67,.78,.86,.945,1]
    face.oval(24,radial,(u,v,t)=>{
      const n=Math.sqrt(Math.max(0,1-t*t))*(.010+.018*bell((t-.785)/.181,0)+.004*bell(u/.38,(v+.58)/.3))
      const warm=.22+.64*bell((u+.15)/.54,(v-.15)/.56)
      return ear(u,v,n,tint.copy(skin).lerp(warmth,warm))
    },sign<0)
    face.oval(24,[.36,.69,.89,1],(u,v,t)=>ear(u,v,-.017*Math.sqrt(Math.max(0,1-t*t)),skin),sign>0)
    face.strip(14,(t,v)=>{
      const a=t*2.8-1.4,r=.31+.068*v
      return ear(.02+r*Math.cos(a),.09+1.36*r*Math.sin(a),.0105+.004*(1-v*v),
        tint.copy(skin).lerp(warmth,.47))
    },sign>0)

    const cx=sign*p.gap,cy=p.eye,rx=p.width,ry=p.height
    const corner=u=>sign*u*(f?.0025:.001)
    function lens(x,y){
      const u=(x-cx)/rx,v=(y-cy-corner(u))/ry
      return front(x,y)-.0013-.0065*Math.max(0,1-u*u-v*v)
    }
    eye.oval(32,[.26,.51,.74,.88,1],(u,v)=>{
      const x=cx+rx*u,y=cy+ry*v+corner(u)
      return eye.add(x,y,lens(x,y),tint.copy(white).lerp(warmth,.14*smooth(v,.4,1)))
    })
    // Light falls through the lower iris. Close concentric stops preserve
    // a crisp limbal ring and pupil without a stack of coplanar circles.
    const ix=cx-sign*.0012,iy=cy+.0008
    const iw=rx*.588,ih=ry*.934
    const irisZ=(x,y)=>lens(x,y)-.0011-.0014*Math.max(0,1-((x-ix)/iw)**2-((y-iy)/ih)**2)
    eye.oval(28,[.50,.615,.66,.76,.909,.948,1],(u,v,t)=>{
      const x=ix+iw*u,y=iy+ih*v
      tint.copy(pupil).lerp(iris,smooth(t,.615,.68))
      tint.lerp(amber,.23*smooth(-v,.06,.83)*smooth(t,.62,.76))
      tint.lerp(ring,smooth(t,.90,.97))
      return eye.add(x,y,irisZ(x,y),tint)
    })
    for(const [dx,dy,r] of [[.0047,.0061,.00295],[-.0057,-.0066,.00117]]){
      spark.oval(12,[.69,1],(u,v,t)=>{
        const x=ix+dx+u*r,y=iy+dy+v*r
        return spark.add(x,y,irisZ(x,y)-.00043-.001*(1-t*t),glint)
      })
    }
    // Upper lid, fine lower rim and a tapered eyebrow above the socket.
    face.strip(28,(t,v)=>{
      const a=Math.PI*(1-t),u=Math.cos(a),h=Math.sin(a)
      const w=.00042+.0023*h+(f?.00125:.00047)*t
      const x=cx+sign*(rx+v*w)*u
      const y=cy+(ry+v*w)*h+corner(sign*u)
      return face.add(x,y,lens(x,y)-.00191-.00073*(1-v*v),lid)
    },sign<0)
    if(f)face.strip(8,(t,v)=>{
      const x=cx+sign*(rx-.001+.008*t)
      const y=cy+.003+.004*t*t+v*(.00014+.0022*(1-t))
      return face.add(x,y,front(x,y)-.0032+.0025*t,lid)
    },sign<0)
    face.strip(24,(t,v)=>{
      const a=t*Math.PI,u=Math.cos(a),w=.0006+.00048*Math.sin(a)
      const x=cx+sign*(rx+v*w)*u
      const y=cy-(ry+v*w)*Math.sin(a)+corner(sign*u)
      return face.add(x,y,lens(x,y)-.00032,tint.copy(warmth).lerp(shadow,.23))
    },sign<0)
    face.strip(27,(t,v)=>{
      const x=sign*(.022+.064*t)
      const w=p.brow*(.06+.94*Math.sin(Math.PI*t)**.43)*(1.14-.53*t)
      const y=(f?.155:.157)+(f?.014:.009)*Math.sin(Math.PI*t)-.005*t+v*w
      return face.add(x,y,front(x,y)-.0013-.0025*(1-v*v),brow)
    },sign<0)
    // Slightly darker nostrils on the underside of the sculpted tip.
    face.oval(12,[.57,1],(u,v,t)=>{
      const x=sign*.0095+.0031*u,y=.061+.00126*v+.0006*u*sign
      return face.add(x,y,front(x,y)-.00052,tint.copy(shadow).lerp(warmth,t*.7))
    })
  }

  face.strip(36,(t,v)=>{
    const u=2*t-1,x=p.smile*u
    const y=smile(x)+v*(.00056+.00144*Math.sin(t*Math.PI)**.31)
    return face.add(x,y,front(x,y)-.00113-.00054*(1-v*v),tint.copy(crease).lerp(lid,.45*(1-v*v)))
  })
  return [face.finish(),eye.finish(),spark.finish()]
}

export function face(group,style){
  const head=group.getObjectByName('Head')
  if(!head||!Object.hasOwn(profiles,style))throw Error('Expected a Walker head and E, F or G')
  const original=head.getObjectByName('HeadForm')
  if(original)original.visible=false
  // Switching the fitting on an existing clone must not stack faces or
  // dispose geometry that another character is still using.
  for(const child of [...head.children])if(child.userData.walkerFace)head.remove(child)
  if(!cache.has(style))cache.set(style,sculpt(style))
  for(const [i,geometry] of cache.get(style).entries()){
    const mesh=new T.Mesh(geometry,materials[i])
    mesh.name='Face_'+['Skin','Eyes','Catchlights'][i]
    mesh.userData.walkerFace=style
    mesh.castShadow=i===0
    mesh.receiveShadow=true
    head.add(mesh)
  }
  return group
}
