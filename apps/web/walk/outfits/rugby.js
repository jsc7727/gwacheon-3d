// G · cotton rugby shirt, cropped twill and low canvas trainers.
// Rest frame: metres, Y up, -Z forward. The caller owns the neck, head,
// hidden Walker forms, scale and animation of every original pivot.
import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

// The rigid leg joints can lift a trouser pocket through the loose shirt.
// Ease only the seat and the upper twill inside the hem, in shirt space.
// Re-evaluate from rest, never from the previous frame's deformed positions.
function tuck(mesh,joint,spine){
  const pos=mesh.geometry.attributes.position
  const rest=pos.array.slice(),v=new T.Vector3()
  const indices=[]
  for(let i=0;i<pos.count;i++)if(pos.getY(i)>-.24)indices.push(i)
  const leg=joint!==spine.parent
  const forward=new T.Matrix4(),back=new T.Matrix4(),last=new T.Matrix4()
  const update=mesh.updateMatrixWorld
  pos.setUsage(T.DynamicDrawUsage)
  mesh.updateMatrixWorld=function(force){
    update.call(this,force)
    forward.compose(spine.position,spine.quaternion,spine.scale).invert()
    if(leg)forward.multiply(joint.matrix)
    if(last.equals(forward))return
    last.copy(forward)
    back.copy(forward).invert()
    for(const i of indices){
      v.fromArray(rest,i*3).applyMatrix4(forward)
      const t=T.MathUtils.smoothstep(v.y,-.197,-.119)*
        T.MathUtils.smoothstep(rest[3*i+1],-.24,-.122)
      const r=Math.hypot(v.x/.173,v.z/.116)
      if(t>0&&r>1){
        const w=1-t*(1-1/r)
        v.x*=w
        v.z*=w
      }
      v.applyMatrix4(back)
      pos.setXYZ(i,v.x,v.y,v.z)
    }
    pos.needsUpdate=true
  }
}

export function outfit(group,physical=false){
  const pine=0x354c42,knit=0x32473e
  const ivory=0xf4e7ce,thread=0xe3d4b9,edge=0xfff3df
  const tan=0xc9af8d,crease=0xac906e,stitch=0xe1c9a5,lining=0x93785b
  const navy=0x303651,rubber=0xf0e6d6,laces=0xfff5df,welt=0xc8b99d
  const skin=0xf3bc94,nail=0xf9c9ab
  const material=new T.MeshStandardMaterial({roughness:.866,vertexColors:true})
  const {sin,cos,PI,abs,pow,sign}=Math
  const TAU=2*PI
  const palette=new Map(),parts=new Map()
  let batch
  function use(name,wear){
    const key=physical?name+'_'+wear:name
    if(!parts.has(key)){
      const joint=group.getObjectByName(name)
      if(!joint)throw Error('Walker pivot missing '+name)
      parts.set(key,{joint,wear,geos:[]})
    }
    batch=parts.get(key).geos
  }
  function add(src,shade){
    const g=src.index?src.toNonIndexed():src
    if(src!==g)src.dispose()
    g.deleteAttribute('uv')
    const p=g.attributes.position
    const colors=new Float32Array(p.count*3)
    for(let i=0;i<p.count;i++){
      const key=typeof shade==='function'?shade(i):shade
      if(!palette.has(key))palette.set(key,new T.Color(key))
      const tint=palette.get(key)
      const v=1+.027*sin(p.getX(i)*354+p.getZ(i)*466)*cos(p.getY(i)*386)
      colors.set([tint.r*v,tint.g*v,tint.b*v],i*3)
    }
    g.setAttribute('color',new T.BufferAttribute(colors,3))
    batch.push(g)
  }
  function mesh(points,indices,c){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(points,3))
    g.setIndex(indices)
    g.computeVertexNormals()
    add(g,c)
  }
  function oval(c,x,y,z,rx,ry,rz,roll=0,pitch=0,n=10){
    const g=new T.SphereGeometry(1,n,8)
    add(g.scale(rx,ry,rz).rotateX(pitch).rotateZ(roll).translate(x,y,z),c)
  }
  function cord(c,r,pts,detail=7,sides=6,closed=false){
    const curve=new T.CatmullRomCurve3(pts.map(a=>new T.Vector3(...a)),closed)
    add(new T.TubeGeometry(curve,detail,r,sides,closed),c)
  }
  // Row = height, radii X and Z, centres Z and X. One continuous normal
  // field across the knitted colour changes; only the face tint steps.
  function loft(c,rows,n=32,power=.91,warp=null,caps=true){
    const pts=[],indices=[],tints=[]
    const curve=a=>sign(a)*pow(abs(a),power)
    rows.forEach(([h,w,d,z=0,x=0],i)=>{
      for(let j=0;j<n;j++){
        const a=TAU*j/n,v=[x+w*curve(sin(a)),h,z-d*curve(cos(a))]
        if(warp)warp(v,a,h,i)
        pts.push(...v)
        if(!i)continue
        const u=(i-1)*n+j,t=(i-1)*n+(j+1)%n
        indices.push(u,u+n,t,t,u+n,t+n)
      }
      if(i)tints.push(typeof c==='function'?c((h+rows[i-1][0])/2):c)
    })
    const sideCount=indices.length
    if(caps)for(const up of [false,true]){
      const first=up?(rows.length-1)*n:0
      const k=pts.length/3
      pts.push(...pts.slice(first*3,(first+n)*3))
      for(let i=1;i<n-1;i++){
        if(up)indices.push(k,k+i+1,k+i)
        else indices.push(k,k+i,k+i+1)
      }
    }
    mesh(pts,indices,i=>i<sideCount?tints[Math.floor(i/(6*n))]:
      i<sideCount+3*(n-2)?tints[0]:tints.at(-1))
  }
  function panel(c,path,depth){
    // Close the back of a curved facing, with a separately shaded bound edge.
    const n=path.length
    const pts=[...path,...path.map(([x,y,z])=>[x,y,z+depth])].flat()
    const indices=[]
    for(let i=1;i<n-1;i++)indices.push(0,i,i+1,n,n+i+1,n+i)
    for(let i=0;i<n;i++){
      const j=(i+1)%n
      indices.push(i,i+n,j,j,i+n,j+n)
    }
    let area=0
    for(let i=0;i<n;i++){
      const [x,y]=path[i],[u,v]=path[(i+1)%n]
      area+=x*v-u*y
    }
    if(area*depth>0)indices.reverse()
    mesh(pts,indices,c)
  }
  use('Hips','pants')
  loft(tan,[[-.094,.087,.065,.002],[-.081,.128,.089,.006],[-.055,.162,.107,.014],
    [-.015,.168,.116,.009],[.042,.161,.111,.006],[.068,.15,.104]],32,.85)
  use('Spine','top')
  const drape=(p,a,h)=>{
    const loose=1-T.MathUtils.smoothstep(h,.04,.39)
    const wrinkle=.0056*sin(5*a+8*h)+.0039*cos(9*a-7*h)+.0028*sin(13*a-16*h)
    const side=sin(a),front=cos(a)
    const fold=loose*(wrinkle+.004*sin(3*a+46*h))+.0025*sin(4*a+3*h)
    p[0]+=side*fold
    p[2]-=front*fold
    // Soft ease over the waistband and seat, carried into the rib knit.
    p[2]-=.012*front*(1-T.MathUtils.smoothstep(h,-.045,.109))
    p[1]+=loose*(.009*sin(a*3+7*h)+.008*sin(a*2-5*h)+.006*sin(a+2))
    p[1]+=.007*cos(a*2)*Math.exp(-((h-.27)**2)/.024)
    if(h>.30)p[1]-=.034*side*side*shoulderEase(h)
  }
  const shoulderEase=h=>T.MathUtils.smoothstep(h,.30,.43)
  loft(h=>(h<-.046||h>.068&&h<.171||h>.280&&h<.37)?ivory:pine,[
    [-.112,.178,.131,.001],[-.109,.187,.134,.001],[-.102,.191,.136],[-.089,.191,.136],
    [-.052,.194,.138],[-.046,.194,.138],[-.038,.198,.139],[-.026,.201,.144],
    [-.004,.203,.145],[.017,.198,.138],[.032,.194,.133],[.048,.195,.136],
    [.068,.191,.133],[.087,.189,.13],[.116,.188,.132],[.134,.184,.128],
    [.154,.179,.123],[.171,.176,.121],[.211,.175,.122,-.002],[.258,.178,.123,-.003],
    [.280,.179,.123,-.003],[.325,.183,.121,-.006],[.37,.19,.116,-.003],
    [.392,.197,.109,-.001],[.415,.202,.101],[.432,.19,.095,.001],
    [.447,.166,.09,.002],[.46,.136,.081,.002],[.467,.099,.072,.002],[.469,.062,.058,.003]
  ],76,.89,drape)
  // Cotton rib with tiny flutes around the turned hem.
  loft(ivory,[[-.114,.179,.132],[-.111,.188,.136],[-.106,.193,.138],[-.094,.193,.139],
    [-.059,.196,.14],[-.049,.196,.14],[-.046,.194,.139]],192,.89,(p,a,h)=>{
    drape(p,a,h)
    const fold=.0011*cos(62*a)
    p[0]+=sin(a)*fold;p[2]-=cos(a)*fold
  },false)
  // Open collar. Only the cloth is modelled here, the character's neck is separate.
  loft(ivory,[[.437,.086,.078],[.458,.092,.081],[.476,.086,.075],[.486,.077,.071],
    [.488,.071,.068],[.485,.063,.062]],42,.97,(p,a)=>{
      p[1]-=.055*Math.max(0,cos(a))**5
    },false)
  const tape=[[.295,.018,-.134],[.304,.019,-.135],[.334,.018,-.134],[.37,.018,-.126],
    [.408,.019,-.114],[.432,.025,-.104],[.443,.034,-.095]]
  for(let i=1;i<tape.length;i++){
    const [h,w,z]=tape[i-1],[u,r,d]=tape[i]
    panel(ivory,[[-w,h,z],[w,h,z],[r,u,d],[-r,u,d]],.011)
  }
  for(const s of [-1,1]){
    const collar=[[.012,.419,-.116],[.043,.427,-.114],[.086,.396,-.107],
      [.107,.453,-.061],[.072,.488,-.037],[.04,.464,-.079]].map(([x,y,z])=>[s*x,y,z])
    panel(ivory,collar,.013)
    cord(edge,.0018,collar.slice(1,5),12)
    cord(thread,.0011,tape.map(([h,w,z])=>[s*(w-.004),h,z-.0017]),14)
  }
  cord(thread,.0014,[[-.016,.302,-.136],[0,.301,-.137],[.016,.302,-.136]],5)
  for(const [h,z] of [[.354,-.134],[.408,-.117]]){
    oval(thread,0,h,z,.009,.009,.004)
    oval(edge,0,h,z-.002,.007,.007,.003)
    for(const s of [-1,1])oval(0xaa8c69,.0023*s,h,z-.005,.00085,.001,.0007,0,0,7)
  }

  for(const s of [-1,1]){
    const k=s<0?'L':'R'
    use('Upper'+k,'sleeve')
    function sleeve(p,a,h){
      const wave=.0029*cos(a*6-10*h)+.002*sin(11*a+12*h)
      p[0]+=sin(a)*wave;p[2]-=cos(a)*wave
      p[1]+=.008*sin(a*2+s*.55)+.007*cos(a-.5)*sin(h*18)-.012*T.MathUtils.smoothstep(h,-.08,.04)
    }
    // The dropped sleeve rolls inward over the deltoid. The highest part
    // is medial to the shoulder pivot to keep the outline sloped in motion.
    loft(h=>h<-.258||h>-.151&&h<-.063?ivory:pine,[
      [-.35,.034,.042,.012,.048*s],[-.336,.058,.062,.011,.047*s],
      [-.309,.072,.073,.008,.046*s],[-.285,.073,.075,.005,.043*s],
      [-.258,.068,.074,.003,.04*s],[-.229,.071,.075,.002,.039*s],
      [-.198,.067,.074,.001,.034*s],[-.151,.068,.076,.001,.027*s],
      [-.105,.068,.078,.002,.02*s],[-.063,.071,.081,.003,.013*s],
      [-.026,.069,.083,.003,.003*s],[-.002,.063,.078,.002,-.01*s],
      [.014,.053,.069,.002,-.022*s],[.027,.045,.057,.002,-.04*s],
      [.036,.034,.042,.002,-.057*s],[.04,.019,.027,.002,-.073*s]
    ],48,.94,sleeve)
    use('Lower'+k,'sleeve')
    const gather=(p,a,h)=>{
      const f=.0031*cos(a*7-12*h)+.0022*sin(a*10+15*h)
      p[0]+=sin(a)*f;p[2]-=cos(a)*f
      p[1]+=.0095*sin(2*a+26*h)+.006*cos(3*a-15*h)
    }
    loft(h=>h>-.054?ivory:pine,[
      [-.195,.043,.046,-.014],[-.189,.051,.055,-.015],
      [-.183,.066,.066,-.014],[-.173,.075,.072,-.013],
      [-.158,.077,.076,-.009],[-.15,.076,.078,-.009],
      [-.137,.066,.068,-.008],[-.13,.066,.069,-.008],
      [-.116,.073,.077,-.006],[-.092,.073,.076,-.004],[-.069,.069,.074,-.002],
      [-.054,.07,.075],[-.034,.073,.078,.003],[-.011,.071,.074,.005],
      [.018,.068,.069,.008],[.04,.051,.052,.008],[.052,.028,.032,.006]
    ],56,.96,gather)
    loft(knit,[[-.243,.039,.043,-.018],[-.239,.044,.047,-.018],[-.231,.045,.046,-.017],
      [-.204,.044,.047,-.016],[-.179,.05,.052,-.015]],120,.97,(p,a,h)=>{
      p[0]+=.0012*sin(a)*cos(34*a)
      p[2]-=.0012*cos(a)*cos(34*a)
      p[1]+=.003*sin(2*a+12*h)
    })
    use('Lower'+k,'skin')
    // Relaxed palm. Four separately tapered fingers curl into the palm,
    // with the thumb coming forward from the radial side.
    loft(skin,[[-.337,.019,.024,-.015,-s*.007],[-.324,.027,.038,-.017,-s*.002],
      [-.305,.03,.044,-.019],[-.276,.032,.041,-.022],[-.25,.028,.034,-.019],[-.223,.027,.033,-.018]],22,.91)
    for(let f=0;f<4;f++){
      const z=-.049+.0202*f
      const h=[.061,.067,.062,.049][f]
      const x=(f===3?-.004:.001)*s
      const r=[.0117,.0119,.011,.0098][f]
      const y=-.312-h
      loft(skin,[[y,.003,.004,z,-s*.021+x],[y+.004,.008,.008,z,-s*.018+x],
        [y+.012,r*.89,r*.84,z,-s*.011+x],[-.312-h*.48,r,r*.91,z,x],
        [-.313,r*1.09,r,z,x],[-.303,r*.87,r*.89,z,x]],18,.993)
      oval(nail,-s*.007+x,y+.013,z,.002,.006,.005,-.45*s,0,8)
    }
    loft(skin,[[-.332,.005,.006,-.081,-s*.009],[-.327,.012,.011,-.08,-s*.006],
      [-.313,.014,.014,-.079],[ -.298,.015,.015,-.07,s*.004],
      [-.282,.018,.021,-.058,s*.007],[-.261,.016,.018,-.047,s*.005]],16)
    oval(nail,s*.001,-.318,-.09,.006,.007,.002,-s*.4,0,9)

    use('Thigh'+k,'pants')
    const trouser=(p,a,h)=>{
      const knees=T.MathUtils.smoothstep(-h,.22,.45)
      const pleat=.0027*sin(5*a+h*7)+.0021*cos(8*a-h*14)+knees*.004*sin(3*a+35*h)
      p[0]+=sin(a)*pleat;p[2]-=cos(a)*pleat
      p[1]+=knees*(.013*cos(2*a+h*15)+.014*s*sin(a+.25))
    }
    loft(tan,[[-.483,.042,.049,.001],[-.461,.066,.072,.001],[-.441,.077,.081,-.002],
      [-.424,.08,.082,-.005],[-.408,.079,.084,-.009],[-.388,.072,.08,-.009],
      [-.375,.073,.082,-.011],[-.355,.077,.087,-.012],
      [-.326,.078,.086,-.01],[-.307,.079,.081,-.007],
      [-.289,.078,.083,-.006],[-.252,.08,.087,-.001],[-.19,.083,.091,.003],
      [-.135,.084,.096,.007],[-.076,.083,.095,.005],[-.033,.081,.089,.003],
      [.012,.076,.083,.004],[.046,.06,.071,.004],[.057,.043,.055,.002]
    ],54,.89,trouser)
    cord(crease,.0018,[[s*.089,-.052,.001],[s*.087,-.13,-.002],[s*.085,-.212,-.007],
      [s*.079,-.318,-.015],[s*.078,-.391,-.012],[s*.08,-.432,-.01]],15)
    cord(crease,.0017,[[s*.059,-.055,-.072],[s*.078,-.1,-.044],[s*.085,-.16,-.017]],9)
    // Rear welt and a narrow parallel stitch follow the seat.
    for(const d of [0,.006])cord(d?stitch:crease,.0018,[[-.05,-.111+d,.086],
      [-.023,-.115+d,.104],[0,-.116+d,.109],[.026,-.115+d,.104],[.051,-.111+d,.086]],11)
    use('Shin'+k,'pants')
    const shinFold=(p,a,h)=>{
      const knee=T.MathUtils.smoothstep(h,-.25,-.012)
      const b=.0023*cos(5*a+6*h)+.0017*sin(8*a-6*h)+knee*.0051*sin(3*a+33*h)
      p[0]+=sin(a)*b;p[2]-=cos(a)*b
      p[1]+=.007*s*sin(a+.31)+.007*sin(2*a-.4)+knee*.013*cos(2*a+s*16*h)
    }
    // A return on the hem makes an open leg instead of a flat end cap.
    loft(h=>h<-.253?0xd0b797:tan,[
      [-.293,.074,.079,.004],[-.289,.077,.081,.004],[-.278,.077,.08,.004],
      [-.258,.076,.08,.004],[-.253,.075,.079,.004],
      [-.25,.073,.078,.004],[-.241,.074,.079,.005],[-.185,.074,.081,.009],
      [-.142,.074,.083,.012],[-.108,.076,.08,.012],[-.082,.077,.084,.011],
      [-.061,.075,.081,.007],[-.049,.072,.079,.003],[-.034,.073,.079,.001],
      [-.02,.078,.085,-.003],[-.009,.079,.085,-.006],[.012,.078,.083,-.009],
      [.03,.075,.08,-.008],[.05,.065,.072,-.004],[.066,.037,.045,-.002]
    ],54,.87,shinFold,false)
    loft(lining,[[-.244,.067,.071,.004],[-.283,.07,.075,.004],[-.293,.074,.079,.004]],
      54,.87,shinFold,false)
    const hem=Array.from({length:36},(_,j)=>{
      const a=TAU*j/36,p=[.077*sign(sin(a))*pow(abs(sin(a)),.87),-.26,
        .004-.081*sign(cos(a))*pow(abs(cos(a)),.87)]
      shinFold(p,a,p[1])
      return p
    })
    cord(stitch,.00135,hem,42,5,true)
    cord(crease,.0016,[[s*.078,-.022,.002],[s*.076,-.058,.01],[s*.077,-.104,.018],
      [s*.075,-.173,.015],[s*.074,-.237,.009],[s*.078,-.278,.009]],16)
    use('Shin'+k,'skin')
    loft(skin,[[-.403,.034,.038],[ -.36,.035,.043],[ -.308,.038,.044,.002],
      [-.27,.041,.046,.003],[-.213,.049,.055,.006],[-.154,.057,.061,.006]],22)
    use('Shin'+k,'socks')
    loft(edge,[[-.451,.037,.045],[ -.405,.033,.04],[-.381,.035,.042],
      [-.357,.036,.044],[ -.342,.038,.045],[-.338,.037,.044],[-.335,.035,.043]],72,.98,(p,a)=>{
      const rib=.00105*sin(32*a)
      p[0]+=sin(a)*rib;p[2]-=cos(a)*rib
    })
    use('Shoe'+k,'shoes')
    // Canvas low-tops. The gum contact patch is 93 mm below the ankle.
    const shoeShape=(p,a,y)=>{
      p[0]*=1+.084*cos(a)
      p[0]-=s*.005*pow(Math.max(0,cos(a)),2)
      p[1]+= .012*pow(Math.max(0,cos(a)),5)
    }
    loft(h=>h<-.085?0x947760:h<-.079?welt:h>-.071&&h<-.065?navy:rubber,[
      [-.0924,.057,.132,-.065],[-.09,.063,.138,-.065],
      [-.085,.066,.139,-.065],[-.079,.068,.141,-.065],[-.071,.068,.141,-.065],
      [-.065,.068,.141,-.065],[-.057,.068,.141,-.065],[-.049,.067,.14,-.065],
      [-.046,.064,.137,-.065]
    ],52,.74,shoeShape)
    loft(navy,[
      [-.051,.066,.138,-.064],[-.04,.065,.135,-.061],[-.022,.062,.126,-.055],
      [-.008,.059,.105,-.035],[.004,.055,.085,-.019],[.016,.052,.072,-.007],
      [.025,.05,.064,-.001],[.031,.049,.059,.004],[.034,.046,.055,.004],
      [.031,.042,.049,.004]
    ],46,.84,(p,a,y)=>{shoeShape(p,a,y);p[1]-=T.MathUtils.smoothstep(y,-.04,.02)*.014*sin(a)**2},false)
    // Rubber toe band bends up over the end of the canvas.
    loft(rubber,[[-.048,.061,.046,-.161],[-.04,.062,.046,-.161],
      [-.031,.059,.043,-.159],[-.02,.053,.039,-.155],[-.012,.041,.026,-.147],[-.011,.026,.018,-.144]
    ],24,.8,shoeShape)
    oval(0x3a415b,0,.006,-.091,.042,.019,.068,0,-.55,16)
    // Laces cross on the instep; a contrasting welt remains visible on the sides.
    const eye=i=>[-.14+.0169*i,-.005+.0104*i,.033-.0017*i]
    for(let i=0;i<6;i++){
      const [z,y,x]=eye(i)
      for(const sign of [-1,1]){
        oval(welt,x*sign,y,z,.0056,.0035,.0054,0,-.52,8)
        oval(0x272d41,x*sign,y+.002,z,.0036,.0024,.0034,0,-.52,7)
        if(i<5){
          const [b,h,w]=eye(i+1)
          cord(laces,.003,[[x*sign,y+.002,z],[0,(y+h)*.5+.006+(sign>0?.001:0),(z+b)*.5],[-w*sign,h+.002,b]],6)
        }
      }
    }
    cord(laces,.0034,[[0,.052,-.059],[-.018,.058,-.066],[-.033,.055,-.058],[-.025,.052,-.05],
      [0,.05,-.06],[.022,.054,-.065],[.033,.057,-.06],[.024,.055,-.048],[0,.052,-.059]],22)
    for(const side of [-1,1]){
      cord(welt,.0014,[[side*.052,.007,.006],[side*.056,-.004,-.044],
        [side*.055,-.012,-.078],[side*.054,-.031,-.12],[side*.051,-.046,-.134]],12)
      cord(welt,.0013,[[side*.036,.019,.051],[side*.043,.004,.047],[side*.052,-.018,.04],
        [side*.055,-.046,.037]],11)
    }
    for(let i=0;i<8;i++){
      const z=.033-.024*i
      cord(0x715943,.0017,[[-.037,-.0916,z],[0,-.0916,z-.009],[.037,-.0916,z]],5,5)
    }
  }
  for(const {joint,wear,geos} of parts.values()){
    const geometry=mergeGeometries(geos)
    const mesh=new T.Mesh(geometry,material)
    mesh.name='Rugby_'+joint.name+(physical?'_'+wear:'')
    if(physical)mesh.userData.wear=wear
    else if(/^(Hips|Thigh[LR])$/.test(joint.name))tuck(mesh,joint,group.getObjectByName('Spine'))
    mesh.castShadow=mesh.receiveShadow=true
    joint.add(mesh)
    for(const g of geos)g.dispose()
  }
  return group
}
