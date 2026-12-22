// City commuters. Local Walker coordinates in metres, Y up and -Z ahead.
// The prototype supplies a separate head and neck. Retain its pivot chain.
import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

const wool=0x263751,satin=0x344967,shadow=0x192638,edge=0x475a70
const shirt=0xeff4f6,ivory=0xdbe4ec,tie=0x874552,knot=0x743742
const grey=0x686e78,welt=0x515964,press=0x777e89
const leather=0x51342b,dark=0x2c211f,hide=0x6b4837,piping=0x91664b,metal=0xbda785
const skin=0xf3bc94,nail=0xf6c6a7,ink=0x191b22
const {sin,cos,PI,sign,abs}=Math
const sides=[-1,1],tau=2*PI
const signed=(x,a)=>sign(x)*abs(x)**a

export function outfit(group){
  const material=new T.MeshStandardMaterial({roughness:.785,vertexColors:true})
  const buckets=new Map(),palette=new Map()
  let bucket
  function use(name){
    const joint=group.getObjectByName(name)
    if(!joint)throw Error('Missing Walker pivot '+name)
    bucket=[]
    buckets.set(joint,bucket)
  }
  function add(c,g){
    g.deleteAttribute('uv')
    if(!g.attributes.normal)g.computeVertexNormals()
    if(!palette.has(c))palette.set(c,new T.Color(c))
    const colour=palette.get(c),rgb=new Float32Array(g.attributes.position.count*3)
    for(let i=0;i<rgb.length;i+=3)colour.toArray(rgb,i)
    g.setAttribute('color',new T.BufferAttribute(rgb,3))
    bucket.push(g)
  }
  function surface(c,p,t){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(p,3))
    g.setIndex(t)
    add(c,g)
  }
  function oval(c,x,y,z,w,h,d,roll=0,pitch=0,n=10){
    add(c,new T.SphereGeometry(1,n,7).scale(w,h,d).rotateX(pitch).rotateZ(roll).translate(x,y,z))
  }
  function seam(c,r,nodes,n=8,closed=false){
    const curve=new T.CatmullRomCurve3(nodes.map(x=>new T.Vector3(...x)),closed)
    add(c,new T.TubeGeometry(curve,n,r,6,closed))
  }
  // Horizontal fabric sections: height, radii, then centre Z/X.
  function loft(c,rows,n=28,power=.9,adjust=()=>{}){
    const p=[],t=[]
    for(const [i,[y,w,d,z=0,x=0]] of rows.entries()){
      for(let j=0;j<n;j++){
        const a=tau*j/n
        const point=[x+w*signed(sin(a),power),y,z-d*signed(cos(a),power)]
        adjust(point,a,y)
        p.push(...point)
        if(i){
          const k=(i-1)*n+j,l=(i-1)*n+(j+1)%n
          t.push(k,k+n,l,l,k+n,l+n)
        }
      }
    }
    for(const up of [false,true]){
      const i=up?(rows.length-1)*n:0,b=p.length/3
      p.push(...p.slice(i*3,(i+n)*3))
      for(let j=1;j<n-1;j++){
        if(up)t.push(b,b+j+1,b+j)
        else t.push(b,b+j,b+j+1)
      }
    }
    surface(c,p,t)
  }

  use('Hips')
  loft(grey,[[-.086,.092,.071,.003],[-.072,.132,.086,.004],[-.045,.159,.096,.006],
    [-.012,.155,.099,.004],[.043,.144,.095],[.067,.136,.092]],40,.83)

  use('Spine')
  const coat=[
    [-.084,.168,.137,.003],[-.081,.182,.145,.003],[-.075,.188,.149,.003],
    [-.056,.19,.151,.004],[-.028,.188,.145,.004],[.016,.184,.139,.003],
    [.065,.175,.128],[.111,.167,.118],[.148,.165,.113],
    [.189,.167,.116,-.003],[.236,.176,.121,-.006],[.29,.187,.125,-.007],
    [.34,.193,.124,-.005],[.375,.199,.118,-.002],[.401,.201,.108],
    [.419,.193,.098,.001],[.437,.172,.091,.002],[.448,.151,.084,.003],
    [.46,.113,.075,.002],[.465,.084,.069],[.469,.059,.058,-.003]
  ]
  loft(wool,coat,64,.83,(p,a,y)=>{
    const f=1-T.MathUtils.smoothstep(y,.01,.24)
    p[1]+=f*(.034*Math.max(0,cos(a))**38+.005*sin(4*a+.4))
    p[2]+=(.0028*sin(9*a+12*y)+.002*sin(6*a-20*y))*f
    p[1]-=.021*sin(a)**2*T.MathUtils.smoothstep(y,.32,.438)
  })
  // Fit the shirt, tie, lapel and pockets to the curved coat rather than
  // placing flat rectangles in front of the chest.
  function chest(x,y,d=0){
    let i=1
    while(i<coat.length-1&&coat[i][0]<y)i++
    const lo=coat[i-1],hi=coat[i],t=T.MathUtils.clamp((y-lo[0])/(hi[0]-lo[0]),0,1)
    const lerp=k=>(lo[k]||0)*(1-t)+(hi[k]||0)*t
    const w=lerp(1),r=lerp(2)
    return [x,y,lerp(3)-r*Math.max(.007,1-abs(x/w)**(2/.83))**(.83/2)-d]
  }
  function facing(c,rows,depth,roll=.002){
    const p=[],idx=[],n=7
    for(const [i,[h,left,right]] of rows.entries()){
      for(let j=0;j<=n;j++){
        const f=j/n
        p.push(...chest(T.MathUtils.lerp(left,right,f),h,depth+roll*sin(PI*f)))
        if(i&&j){
          const k=(i-1)*(n+1)+j-1
          idx.push(k,k+n+1,k+1,k+1,k+n+1,k+n+2)
        }
      }
    }
    surface(c,p,idx)
  }
  facing(shirt,[[.164,-.009,.009],[.213,-.028,.028],[.29,-.058,.058],
    [.365,-.079,.079],[.416,-.082,.082],[.448,-.068,.068],[.46,-.06,.06]],.005)
  facing(tie,[[.178,-.002,.002],[.227,-.025,.025],[.316,-.019,.019],
    [.385,-.014,.014],[.412,-.013,.013]],.011,.004)
  facing(knot,[[.389,-.011,.011],[.408,-.021,.021],[.42,-.019,.019]],.016,.006)
  loft(shirt,[[.44,.083,.076],[.466,.08,.073],[.477,.073,.069],[.48,.066,.065],
    [.478,.059,.058]],36,.92,(p,a)=>{p[1]-=.049*Math.max(0,cos(a))**5})
  for(const s of sides){
    const mirror=rows=>rows.map(([h,a,b])=>s===1?[h,a,b]:[h,-b,-a])
    facing(satin,mirror([[.146,0,.009],[.195,.017,.031],[.251,.036,.061],
      [.317,.057,.097],[.363,.07,.122],[.377,.075,.107],[.416,.078,.089]]),.011,.004)
    facing(satin,mirror([[.377,.091,.101],[.392,.071,.125],[.418,.072,.118],
      [.447,.066,.091],[.459,.064,.069]]),.012,.003)
    facing(shirt,mirror([[.378,.047,.05],[.399,.025,.059],[.423,.013,.066],
      [.446,.033,.067],[.462,.048,.058]]),.02,.003)
    seam(edge,.0013,[[.006,.16],[.036,.251],[.069,.356],[.076,.407]]
      .map(([x,y])=>chest(x*s,y,.013)),11)
    const flap=mirror([[.032,.083,.159],[.04,.078,.161],[.062,.077,.161],[.067,.08,.156]])
    facing(shadow,flap,.009)
    facing(wool,flap.map(([h,l,r])=>[h+.005,l,r]),.013)
    seam(satin,.0016,[chest(s*.08,.065,.016),chest(s*.118,.068,.017),chest(s*.157,.072,.015)])
    seam(shadow,.0013,[[s*.081,-.073,.133],[s*.078,.012,.125],[s*.069,.152,.102],[s*.091,.315,.108]],12)
  }
  facing(ivory,[[.289,.086,.136],[.31,.091,.132],[.317,.1,.108]],.009)
  facing(satin,[[.283,.077,.14],[.296,.074,.144],[.301,.076,.142]],.015)
  seam(shadow,.002,[chest(.006,-.044,.005),chest(-.005,.046,.006),
    chest(-.006,.117,.006),chest(0,.161,.006)],11)
  for(const h of [.073,.147]){
    const [x,y,z]=chest(.007,h,.01)
    oval(ink,x,y,z,.010,.010,.004)
    oval(0x596272,x,y,z-.004,.006,.006,.0015)
  }
  seam(shadow,.0013,coat.slice(1,-2).map(([h,w,d,z=0])=>[0,h,z+d+.001]),26)

  for(const s of sides){
    const k=s<0?'L':'R'
    use('Upper'+k)
    const sleeve=(p,a,h)=>{
      const v=.0019*sin(6*a+h*17)+.001*cos(3*a-h*38)
      p[0]+=sin(a)*v;p[2]-=cos(a)*v
      p[1]+=.006*sin(2*a+12*h)
    }
    loft(wool,[[-.346,.029,.037,.007,.048*s],[-.333,.048,.048,.005,.048*s],
      [-.31,.055,.057,.008,.047*s],[-.292,.058,.059,.004,.046*s],
      [-.279,.054,.056,.001,.044*s],[-.263,.059,.061,.002,.042*s],
      [-.246,.056,.058,0,.04*s],[-.207,.058,.062,0,.035*s],
      [-.16,.059,.064,.002,.029*s],[-.086,.062,.069,.003,.022*s],
      [-.037,.063,.072,.002,.01*s],[-.007,.06,.071,.001,-.003*s],
      [.012,.052,.06,.001,-.014*s],[.025,.041,.048,0,-.03*s],
      [.033,.024,.031,0,-.05*s]],40,.95,sleeve)
    use('Lower'+k)
    loft(wool,[[-.227,.045,.05,-.018],[-.223,.049,.054,-.018],
      [-.21,.049,.054,-.017],[-.174,.047,.055,-.014],[-.098,.055,.06,-.006],
      [-.07,.057,.064,-.004],[-.052,.054,.061,-.002],[-.042,.059,.064,-.001],
      [-.025,.058,.064,.004],[-.01,.059,.061,.008],[.019,.054,.057,.009],
      [.034,.049,.043,.006],[.048,.031,.025,.002]],40,.95,sleeve)
    loft(shirt,[[-.249,.04,.043,-.019],[-.245,.042,.046,-.019],
      [-.213,.042,.047,-.018]],24,.93)
    for(let i=0;i<3;i++)oval(ink,.044*s,-.204+i*.018,.005,.0045,.006,.006)
    seam(shadow,.0013,[[s*.04,-.215,.011],[s*.043,-.166,.018],[s*.047,-.081,.033]])
    // Left wrist follows the handle, right hand hangs with staggered digits.
    const held=s<0
    const wrist=held?-.021:0
    loft(skin,[[-.328,.022,.033,-.017,wrist],[-.315,.029,.044,-.018,wrist],
      [-.293,.033,.045,-.019,wrist],[-.273,.032,.038,-.02,.68*wrist],
      [-.25,.028,.033,-.018,.25*wrist],[-.23,.028,.034,-.018]],20,.93)
    for(let i=0;i<4;i++){
      const z=-.048+i*.0205
      const y=held?-.351:-.313-[.064,.069,.063,.052][i]
      const tip=held?-.001:-.023
      loft(skin,[[y,.004,.005,z,tip],[y+.004,.008,.008,z,tip+.003*s],
        [y+.011,.0105,.009,z,held?-.018:-.011],[y+.02,.0114,.0097,z,held?-.029:-.004],
        [-.317,.012,.0103,z,wrist],[-.308,.011,.01,z,wrist]],14,.98)
      if(!held)oval(nail,-.001,y+.013,z,.002,.005,.005,-.33,0,7)
    }
    loft(skin,[[-.331,.006,.007,-.079,wrist-.008*s],[-.321,.012,.013,-.078,wrist],
      [-.305,.015,.016,-.072,wrist],[-.286,.018,.022,-.056,wrist*.7],[-.268,.013,.016,-.05,wrist*.5]],13)
    if(held){
      // Rounded gussets, bound edges, brass catches and a stitched handle.
      // The narrow dimension points across the leg, leaving its swing free.
      const handle=[[-.052,-.419,-.108],[-.047,-.359,-.102],[-.023,-.334,-.078],
        [-.018,-.331,-.019],[-.023,-.334,.04],[-.047,-.359,.064],[-.052,-.419,.07]]
      seam(dark,.012,handle,23)
      seam(hide,.0026,handle.map(([x,y,z])=>[x-.009,y-.004,z]),22)
      loft(leather,[[-.669,.039,.176,-.017,-.052],[-.664,.051,.193,-.017,-.052],
        [-.652,.054,.198,-.017,-.052],[-.44,.052,.195,-.017,-.052],
        [-.414,.046,.189,-.017,-.052],[-.406,.035,.174,-.017,-.052]],54,.23)
      loft(hide,[[-.497,.053,.198,-.017,-.053],[-.494,.056,.2,-.017,-.053],
        [-.433,.055,.196,-.017,-.053],[-.412,.046,.19,-.017,-.053],
        [-.403,.03,.174,-.017,-.053]],48,.25)
      for(const z of [-.108,.07]){
        oval(metal,-.052,-.407,z,.018,.01,.019)
        oval(dark,-.107,-.505,z,.008,.036,.018)
        oval(metal,-.114,-.506,z,.005,.018,.013)
      }
      seam(piping,.002,[[-.106,-.494,-.193],[-.111,-.492,-.095],[-.111,-.492,.064],[-.106,-.494,.159]],16)
      seam(dark,.0025,[[-.099,-.44,-.201],[-.097,-.632,-.2],[-.097,-.652,-.18],
        [-.102,-.658,-.015],[-.097,-.652,.149],[-.097,-.632,.166],[-.099,-.44,.166]],30)
    }

    use('Thigh'+k)
    const pressFold=(p,a,h)=>{
      const front=Math.max(0,cos(a))
      const w=.002*cos(5*a+7*h)+.0016*sin(7*a-9*h)
      p[0]+=w*sin(a);p[2]-=w*cos(a)+.004*front**46
      p[1]+=.008*sin(a*2+h*15)+s*.003*cos(a)
    }
    loft(grey,[[-.472,.039,.049,-.001],[-.456,.058,.065,-.005],
      [-.432,.066,.073,-.008],[-.418,.068,.074,-.009],
      [-.402,.063,.071,-.009],[-.385,.065,.072,-.009],
      [-.369,.068,.075,-.008],[-.328,.066,.073,-.005],
      [-.255,.072,.081,-.004],[-.171,.078,.089,.002],
      [-.125,.08,.093,.004],[-.08,.081,.093,.005],[-.053,.081,.09,.005],
      [-.023,.077,.081,.004],[.015,.072,.076,.003],[.04,.06,.065,.003]],45,.89,pressFold)
    seam(welt,.0014,[[.081*s,-.074,.013],[.079*s,-.16,.006],[.072*s,-.243,.003],
      [.067*s,-.334,-.002],[.067*s,-.419,-.005]],12)
    seam(welt,.0018,[[.055*s,-.036,-.064],[.072*s,-.085,-.042],[.08*s,-.135,-.017]])
    seam(press,.0015,[[0,-.12,-.095],[0,-.195,-.092],[0,-.284,-.091],
      [0,-.35,-.087],[0,-.403,-.083]],12)
    use('Shin'+k)
    loft(grey,[[-.395,.058,.065,-.017],[-.391,.061,.067,-.018],
      [-.38,.061,.068,-.016],[-.365,.06,.066,-.011],[-.349,.054,.06,-.003],
      [-.342,.054,.061,-.003],[-.33,.058,.064,-.006],[-.31,.056,.061,-.004],
      [-.262,.055,.063,.004],[-.194,.058,.066,.01],[-.148,.062,.07,.013],
      [-.092,.065,.074,.014],[-.06,.063,.071,.008],[-.043,.061,.069,.005],
      [-.028,.064,.074,-.001],[-.007,.065,.074,-.008],[.011,.064,.072,-.008],
      [.031,.061,.065,-.006],[.048,.05,.054,-.004],[.058,.032,.035,.001]
    ],45,.9,pressFold)
    seam(welt,.0013,[[s*.065,.009,-.006],[s*.064,-.056,.009],[s*.063,-.132,.014],
      [s*.056,-.235,.008],[s*.056,-.327,.006],[s*.059,-.38,-.013]],14)
    seam(press,.0014,[[0,-.048,-.07],[0,-.09,-.064],[0,-.205,-.059],
      [0,-.292,-.067],[0,-.332,-.074]],12)
    loft(shadow,[[-.447,.038,.043,-.002],[-.407,.039,.046],[-.354,.04,.048,.004]],20)
    use('Shoe'+k)
    const roll=(p,a)=>{
      p[0]*=1+.096*cos(a)
      p[0]-=s*.005*Math.max(0,cos(a))**3
      p[1]+=.017*Math.max(0,cos(a))**6
    }
    // Derby upper, flared welt and raised heel. The sole contacts the
    // ground at 93 mm below Walker's ankle without altering its pivot.
    loft(dark,[[-.093,.051,.052,.022],[-.089,.056,.055,.022],
      [-.077,.056,.056,.021],[-.074,.055,.054,.021]],26,.77)
    loft(ink,[[-.093,.058,.068,-.115],[-.09,.06,.073,-.115],
      [-.077,.061,.08,-.115],[-.074,.06,.08,-.114]],26,.81,(p,a)=>{
      p[1]+=.016*Math.max(0,cos(a))**6
    })
    loft(dark,[[-.078,.06,.138,-.061],[-.074,.063,.14,-.061],
      [-.066,.064,.14,-.061],[-.062,.064,.139,-.061]],42,.79,roll)
    loft(hide,[[-.064,.064,.14,-.061],[-.06,.064,.14,-.061],
      [-.056,.062,.138,-.061]],42,.79,roll)
    loft(leather,[[-.059,.062,.138,-.061],[-.051,.062,.138,-.061],
      [-.039,.061,.136,-.06],[-.032,.059,.129,-.056],
      [-.023,.058,.115,-.045],[-.014,.057,.098,-.032],
      [-.004,.055,.085,-.021],[.007,.053,.077,-.014],
      [.017,.051,.068,-.008],[.026,.049,.059,-.004],[.028,.045,.055,-.004]],42,.87,roll)
    oval(leather,0,.004,-.096,.039,.018,.051,0,-.55,14)
    for(const d of [0,.005])seam(hide,.0011,[[-.053,-.041,-.132+d],
      [-.033,-.023,-.137+d],[0,-.018,-.141+d],[.033,-.023,-.137+d],[.053,-.041,-.132+d]],12)
    for(const side of sides){
      seam(hide,.0015,[[.042*side,.012,.034],[.054*side,-.018,.026],
        [.057*side,-.04,.003],[.06*side,-.052,-.019]],10)
      seam(dark,.0015,[[.026*side,.031,-.07],[.034*side,.002,-.101],[.051*side,-.023,-.089],
        [.059*side,-.049,-.084]],10)
    }
    for(let i=0;i<5;i++){
      const y=-.005+i*.0085,z=-.121+i*.0115
      seam(ink,.0022,[[-.025,y-.003,z],[0,y+.003,z-.003],[.025,y-.003,z]],6)
      for(const t of sides)oval(dark,t*.025,y-.004,z,.004,.0027,.004,0,-.55,7)
    }
  }
  for(const [joint,geos] of buckets){
    const geometry=mergeGeometries(geos)
    const mesh=new T.Mesh(geometry,material)
    mesh.name='Office_'+joint.name
    mesh.castShadow=mesh.receiveShadow=true
    joint.add(mesh)
    for(const g of geos)g.dispose()
  }
  return group
}
