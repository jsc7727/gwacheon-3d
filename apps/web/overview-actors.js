import * as T from 'three'
import {headScale,headDrop} from './citizens/proportions.js'
import {hyundai} from './vehicles/hyundai.js'
import {kia} from './vehicles/kia.js'
import {bmw} from './vehicles/bmw.js'
import {wheels} from './vehicles/wheels.js'
import {carFinish} from './vehicles/finish.js'

// Display-only traffic, in metres. +Y up, +Z forward. A single painted mesh
// per vehicle type keeps windows, lights, wheels and trim in the same draw.
const paints=[0xe8eaeb,0x414b55,0xd3d8de,0xf5f3eb,0x89949c,0x324e6b,0x333639,0xc8b9a6,0x884242,0x728080].map(c=>new T.Color(c))
const buses=[0x398a74,0x427eb5,0x537eab,0x519686].map(c=>new T.Color(c))
const coats=[0x4b596e,0x81695f,0x31535a,0x3d434c,0xb9b4a6,0x9d5f4f,0x7b899c,0xbbc6ce,0x7c7861,0x626177].map(c=>new T.Color(c))
const trousers=[0x323843,0x46576a,0x4b4946,0x333644].map(c=>new T.Color(c))
const skin=new T.Color(0xc98f73),shoe=new T.Color(0x302d2c)
const trim=0x242c34,glass=0x365369,light=0xe6f4ff,tail=0xb93332

// Horizontal chamfered profiles proceed clockwise seen from above.
function ring(y,w,rear,front,r){
  return [[-w+r,y,front],[w-r,y,front],[w,y,front-r],[w,y,rear+r],
    [w-r,y,rear],[-w+r,y,rear],[-w,y,rear+r],[-w,y,front-r]]
}
function model(bus=false,detail=null){
  const xyz=[],rgba=[],emission=[],enamel=[]
  const colour=new T.Color()
  // A null colour marks paint/tailoring. Only these vertices use the palette.
  function face(c,points){
    colour.set(c??0xffffff)
    const lamp=c===light?1:c===tail?2:bus&&(c===glass||c===0x455b66)?3:0
    for(let i=1;i+1<points.length;i++)for(const v of [points[0],points[i],points[i+1]]){
      xyz.push(...v)
      emission.push(lamp)
      if(detail)enamel.push(c===glass?2:c===null?1:0)
      rgba.push(colour.r,colour.g,colour.b,c===null?1:0)
    }
  }
  function shell(c,lo,hi){
    for(let j=0;j<lo.length;j++){
      const k=(j+1)%lo.length
      face(c,[lo[j],lo[k],hi[k],hi[j]])
    }
  }
  function box(c,x,y,z,w,h,d){
    const rect=t=>[[x-w/2,t,z+d/2],[x+w/2,t,z+d/2],[x+w/2,t,z-d/2],[x-w/2,t,z-d/2]]
    const bottom=rect(y-h/2),top=rect(y+h/2)
    shell(c,bottom,top)
    face(c,top)
    face(c,bottom.reverse())
  }
  function geometry(){
    const g=new T.BufferGeometry()
    if(detail){
      const start=xyz.length/3
      wheels({face,shell},detail.kind,detail.brand)
      g.setAttribute('wheel',new T.Uint8BufferAttribute(new Uint8Array(xyz.length/3).fill(1,start),1))
      g.setAttribute('enamel',new T.Uint8BufferAttribute(enamel,1))
    }
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setAttribute('color',new T.Float32BufferAttribute(rgba,4))
    g.setAttribute('lamp',new T.Uint8BufferAttribute(emission,1))
    g.computeVertexNormals()
    g.computeBoundingBox()
    return g
  }
  return {face,shell,box,geometry}
}

export const carNames=['현대 그랜저','현대 아이오닉 5','기아 K5','기아 쏘렌토','BMW 3시리즈','BMW X3']
export function detailedVehicle(kind,brand){
  const g=[hyundai,kia,bmw][brand](model(false,{kind,brand}),kind)
  g.name=carNames[2*brand+kind]
  g.userData.optics=kind?[.9,2.3,.79]:[.881,2.27,.68]
  return g
}

function vehicle(type){
  const bus=type===2,suv=type===1
  const {face,shell,box,geometry}=model(bus)
  const w=bus?1.195:suv?.9:.881, length=bus?5.25:suv?2.30:2.27
  const belt=bus?1.08:suv?1.02:.875, roof=bus?3.02:suv?1.69:1.45
  const bottom=ring(.17,w-.074,-length+.08,length-.08,.16)
  const bumper=ring(bus?.53:.43,w-.047,-length,length,.12)
  const waist=ring(belt-.096,w-.04,-length+.036,length-.046,.17)
  const deck=ring(belt,w-.083,-length+.098,length-.21,.16)
  face(trim,[...bottom].reverse())
  shell(bus?0xe1e8ec:trim,bottom,bumper)
  shell(null,bumper,waist)
  shell(null,waist,deck)
  face(null,deck)

  const rear=bus?-5.09:suv?-2.115:-1.735,front=bus?5.002:suv?1.34:1.27
  const glassBase=ring(belt,w-.094,rear,front,.119)
  const top=ring(roof-.072,w-(bus?.112:.214),rear+(bus?.035:suv?.217:.602),front-(bus?.085:.71),.115)
  const cap=ring(roof,w-(bus?.162:.26),top[4][2]+.056,top[0][2]-.056,.12)
  shell(glass,glassBase,top)
  shell(bus?0xdee4e9:null,top,cap)
  face(bus?0xe6eaec:null,cap)
  // B-pillars and corner posts follow the actual slope of the glass.
  for(const i of [1,3,5,7]){
    const j=(i+1)%8
    const raised=v=>[v[0]+Math.sign(v[0])*.006,v[1],v[2]]
    face(bus?trim:null,[glassBase[i],glassBase[j],top[j],top[i]].map(raised))
  }
  const h=bus?.715:belt-.228
  const r=bus?.495:suv?.35:.318
  for(const s of [-1,1]){
    for(const z of (bus?[-3.01,2.82]:[-1.38,1.38])){
      // Concentric sidewall and hub rings, contact exactly at y=0.
      const wheel=(x,radius)=>Array.from({length:12},(_,j)=>{
        const a=s*j*Math.PI/6
        return [s*x,r+radius*Math.cos(a),z+radius*Math.sin(a)]
      })
      const tyre=wheel(w-.012,r),rim=wheel(w-.008,r*.58)
      shell(0x15191e,wheel(w-.205,r),tyre)
      shell(0x202124,tyre,rim)
      face(0x9da6b0,rim)
      face(0x424a55,wheel(w-.005,r*.31))
    }
    const count=bus?8:suv?3:2
    for(let i=1;i<count;i++){
      const a=rear+.15+(front-rear-.3)*i/count
      const b=top[4][2]+.15+(top[0][2]-top[4][2]-.3)*i/count
      const x=s*(Math.abs(glassBase[2][0])+.007),u=s*(Math.abs(top[2][0])+.007)
      const half=s*(bus?.059:.05)
      face(trim,[[x,belt,a+half],[x,belt,a-half],[u,top[2][1],b-half],[u,top[2][1],b+half]])
    }
    box(light,s*w*.64,h,length-.026,w*.36,.116,.052)
    box(tail,s*w*.66,h,-length+.026,w*.37,.144,.052)
    box(trim,s*(w-.044),bus?2.05:belt+.065,front-.244,.145,.106,.174)
    if(suv)box(trim,s*.548,roof+.025,-.16,.046,.05,2.03)
  }
  box(trim,0,bus?.59:.458,length-.031,w*.75,.2,.062)
  box(0xdce1e4,0,.46,-length+.024,.39,.104,.048)
  if(bus){
    box(0xc3ccd3,0,3.118,-.544,1.63,.196,3.21)
    box(0x616e7b,0,3.223,-1.04,1.16,.014,1.32)
    box(trim,0,2.711,4.963,1.94,.335,.16)
    for(const z of [-.091,4.074]){
      box(trim,1.1,1.504,z,.11,2.408,1.115)
      for(const k of [-1,1])box(0x455b66,1.158,1.511,z+k*.264,.018,1.915,.439)
    }
  }
  const g=geometry()
  g.userData.optics=[w,length,h]
  return g
}

// Elliptical cross sections with shared ring vertices for smooth normals.
// One instanced body, one limb batch, one pair of shoes per walker.
function form(){
  const xyz=[],rgba=[],tri=[]
  function shape(tint,rings,n=8,x=0){
    const colour=new T.Color(tint??0xffffff)
    const first=xyz.length/3
    for(const [y,w,depth,z=0,slant=0] of rings){
      for(let i=0;i<n;i++){
        const a=i*2*Math.PI/n,c=Math.cos(a)
        xyz.push(x+w*Math.sin(a),y+c*slant,z+c*depth)
        rgba.push(colour.r,colour.g,colour.b,tint===null?1:0)
      }
    }
    const top=first+n*(rings.length-1)
    for(let j=first;j<top;j+=n)for(let i=0;i<n;i++){
      const a=j+i,b=j+(i+1)%n
      tri.push(a,b,b+n,a,b+n,a+n)
    }
    for(let i=1;i<n-1;i++)tri.push(first,first+i+1,first+i,top,top+i,top+i+1)
  }
  function geometry(painted=false){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
    g.setIndex(tri)
    if(painted){
      g.setAttribute('color',new T.Float32BufferAttribute(rgba,4))
      g.setAttribute('lamp',new T.Uint8BufferAttribute(new Uint8Array(xyz.length/3),1))
    }
    g.computeVertexNormals()
    g.computeBoundingBox()
    return g
  }
  return {shape,geometry}
}

function torso(){
  const {shape,geometry}=form()
  // Coat hem, waist, chest and dropped shoulder. The collar sits above it.
  shape(null,[[-.082,.161,.115],[-.057,.173,.124],[.113,.147,.114,.005],
    [.30,.177,.139,.019],[.383,.209,.126,.028],[.424,.186,.109,.031],
    [.461,.102,.081,.039]],10)
  shape(0x39404b,[[.442,.106,.084,.036],[.478,.084,.068,.036]],8)
  // The far torso is a single rigid mesh. Use its jaw and neck centre
  // for the same proportions as the detailed Walker, without extra draws.
  const neck=.04,pivot=.505+.062
  function head(tint,rings,n,x=0){
    shape(tint,rings.map(([y,w,d,z,slant=0])=>[
      pivot+(y-pivot)*headScale-headDrop,w*headScale,d*headScale,
      neck+(z-neck)*headScale,slant*headScale
    ]),n,x*headScale)
  }
  head(skin,[[.463,.062,.055,.034],[.548,.055,.063,.04]])
  // The chin projects forward; the lower hairline follows the nape.
  head(skin,[[.505,.032,.042,.085],[.534,.065,.078,.063],
    [.595,.087,.099,.05],[.66,.085,.098,.046],[.707,.062,.077,.035]],10)
  const hair=0x302a29
  head(hair,[[.60,.088,.112,.041,.059],[.657,.098,.115,.04,.019],
    [.716,.083,.096,.042,.003],[.745,.047,.058,.046]],10)
  for(const side of [-1,1]){
    head(skin,[[.556,.006,.01,.04],[.584,.013,.018,.04],[.608,.007,.013,.04]],5,side*.085)
    head(0x472f29,[[.607,.011,.003,.141],[.614,.014,.004,.141]],4,side*.032)
  }
  head(skin,[[.57,.014,.013,.148],[.586,.011,.018,.149],[.614,.008,.005,.146]],6)
  head(0x915b4d,[[.545,.016,.004,.143],[.55,.018,.004,.143]],4)
  // Thin placket and collar opening use fixed fabric colours, while the
  // coat and sleeves take their colour from the same palette.
  shape(0x414854,[[.005,.005,.004,.121],[.113,.005,.004,.119],
    [.30,.005,.004,.158],[.383,.005,.004,.154],[.449,.006,.004,.128]],4)
  shape(0xe0d7c9,[[.36,.006,.004,.158],[.416,.042,.018,.137],[.461,.052,.018,.108]],6)
  return geometry(true)
}

function limb(){
  const {shape,geometry}=form()
  shape(null,[[-.58,.40,.42],[-.44,1,1],[.37,.79,.84],[.57,.46,.49]],6)
  return geometry()
}

function footwear(){
  const {shape,geometry}=form()
  shape(0x999593,[[-.047,.055,.129],[-.025,.057,.131]],6)
  shape(null,[[-.026,.056,.13],[.008,.057,.128],[.052,.047,.072,-.049]],6)
  return geometry(true)
}

// All opaque instances use depth-tested screen-door fading. No alpha sorting
// or shadow-map updates are needed when a vehicle leaves its verified span.
function surface(painted,night,vehicle=false){
  const mat=new T.MeshStandardMaterial({vertexColors:painted,roughness:painted?.39:.8})
  mat.customProgramCacheKey=()=>vehicle?'vehicle-paint-stop':painted?'actor-paint':'actor-limb'
  mat.onBeforeCompile=shader=>{
    shader.vertexShader='attribute float visibility; varying float coverage;\n'+shader.vertexShader.replace(
      '#include <color_vertex>', 'coverage=visibility;\n'+(painted?
        'vColor=vec4(color.rgb*mix(vec3(1.),instanceColor,color.a),1.);':'#include <color_vertex>'))
    shader.fragmentShader='varying float coverage;\n'+shader.fragmentShader.replace('#include <alphatest_fragment>',`
      if(coverage<1. && coverage<=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))))discard;
    `)
    if(!painted)return
    shader.uniforms.actorNight=night
    if(vehicle)shader.vertexShader='attribute vec2 driving; varying vec3 stopTint;\n'+shader.vertexShader
    shader.vertexShader='attribute float lamp; varying vec3 lightTint;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>',`
      #include <begin_vertex>
      // Distinct vehicle parts. Keep private-car glazing dark, and reduce
      // cabin light at the bus windshield to retain its blue reflection.
      ${vehicle?`
        stopTint=lamp==2.?driving.x*vec3(3.5,.026,.003):vec3(0.);
        if((lamp==2.||lamp==1.)&&position.x*driving.y>.41)stopTint+=vec3(4.,1.28,.018);
      `:''}
      lightTint=lamp==1.?vec3(1.6,1.8,2.):lamp==2.?vec3(1.55,.017,.005):
        lamp==3.?vec3(.61,.40,.22)*(normal.z>.75?.30:1.):vec3(0.);
    `)
    shader.fragmentShader=(vehicle?'varying vec3 stopTint;\n':'')+'uniform float actorNight; varying vec3 lightTint;\n'+
      shader.fragmentShader.replace('#include <opaque_fragment>',`
        outgoingLight+=actorNight*lightTint;
        ${vehicle?'outgoingLight+=stopTint;':''}
        #include <opaque_fragment>
      `)
  }
  return mat
}

// One extra instanced draw at night. The first quad lies along the road,
// four camera-facing soft lobes sit at the lamp centres. Depth testing is
// against the restored city and the opaque actors, never the UI or sky.
function lights(capacity,night){
  const data=new T.BufferGeometry()
  const vertices=[],uv=[],indices=[]
  function quad(x,z){
    const start=vertices.length/3
    for(const [u,v] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
      vertices.push(x,0,z)
      uv.push(u,v)
    }
    indices.push(start,start+1,start+2,start,start+2,start+3)
  }
  quad(0,0)
  for(const sign of [-1,1])for(const side of [-1,1])quad(side,sign)
  data.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
  data.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
  data.setIndex(indices)
  const optics=new T.InstancedBufferAttribute(new Float32Array(capacity*4),4)
  data.setAttribute('optics',optics.setUsage(T.DynamicDrawUsage))
  const material=new T.ShaderMaterial({
    uniforms:{actorNight:night},
    transparent:true,blending:T.AdditiveBlending,depthWrite:false,depthTest:true,
    side:T.DoubleSide,forceSinglePass:true,
    vertexShader:`
      attribute float visibility;
      attribute vec4 optics;
      varying vec2 q;
      varying float kind,coverage;
      void main(){
        q=uv; kind=position.z;
        coverage=visibility;
        mat4 view=modelViewMatrix*instanceMatrix;
        vec4 p;
        if(kind==0.){
          float forward=optics.y+.05+(uv.y+1.)*3.;
          p=view*vec4(uv.x*2.,.09+forward*optics.w,forward,1.);
        }else{
          float x=position.x*optics.x*(kind>0.?.64:.66);
          p=view*vec4(x,optics.z,kind*(optics.y+.025),1.);
          // Gentle attenuation at grazing angles. No time-based flicker.
          coverage*=smoothstep(-.75,.25,kind*view[2].z);
          // Keep the soft falloff visible at district scale. Close views
          // retain the compact physical-size halo around each luminaire.
          float footprint=clamp(.002 / projectionMatrix[0][0],1.,2.7);
          p.xy+=uv*(kind>0.?.92:.70)*footprint;
          p.z+=.015;
        }
        gl_Position=projectionMatrix*p;
      }`,
    fragmentShader:`
      uniform float actorNight;
      varying vec2 q;
      varying float kind,coverage;
      void main(){
        float glow;
        if(kind==0.){
          float t=q.y*.5+.5;
          float spread=.18+.48*t;
          float lateral=(abs(q.x)-.29)/spread;
          glow=.38*exp(-lateral*lateral*1.8)*smoothstep(0.,.10,t)*(1.-smoothstep(.05,1.,t));
        }else{
          float d=dot(q,q);
          glow=.81*exp(-d*12.)+.29*exp(-d*3.8);
        }
        vec3 tint=kind<0.?vec3(1.,.013,.004):vec3(.71,.85,1.);
        gl_FragColor=vec4(tint,actorNight*coverage*glow);
        #include <colorspace_fragment>
      }`
  })
  return {data,material,optics}
}

function contact(){
  return new T.ShaderMaterial({
    transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1,
    vertexShader:`
      attribute float visibility;
      varying vec2 q;
      varying float shade;
      void main(){
        q=uv*2.-1.;
        shade=visibility;
        gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec2 q;
      varying float shade;
      void main(){
        float d=length(max(abs(q)-vec2(.48,.62),0.)/vec2(.52,.38));
        gl_FragColor=vec4(.012,.016,.021,.38*shade*(1.-smoothstep(.0,1.,d)));
        #include <colorspace_fragment>
      }`
  })
}

export function createActors(maxCars,maxPeople,night={value:0}){
  const group=new T.Group()
  group.name='OverviewActors'
  const paint=surface(true,night,true),cloth=surface(false,night)
  const matrix=new T.Matrix4()
  function batch(name,g,m,n){
    if(g.userData.optics)g.setAttribute('driving',
      new T.InstancedBufferAttribute(new Float32Array(n*2),2).setUsage(T.DynamicDrawUsage))
    const mesh=new T.InstancedMesh(g,m,n)
    mesh.name=name
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    if(!m.transparent)mesh.instanceColor=new T.InstancedBufferAttribute(new Float32Array(n*3),3).setUsage(T.DynamicDrawUsage)
    const visibility=new T.InstancedBufferAttribute(new Float32Array(n),1).setUsage(T.DynamicDrawUsage)
    g.setAttribute('visibility',visibility)
    mesh.raycast=()=>{}
    mesh.frustumCulled=false
    mesh.visible=false
    mesh.count=0
    group.add(mesh)
    return mesh
  }
  const cars=['Saloon','SUV','Bus'].map((name,i)=>batch(name,vehicle(i),paint,maxCars))
  const probe={value:null}
  const finishPaint=carFinish(surface(true,night,true),probe)
  const detailed=[],used=new Uint16Array(carNames.length)
  function variant(index){
    if(!detailed[index]){
      const g=detailedVehicle(index%2,Math.floor(index/2))
      g.setAttribute('roll',new T.InstancedBufferAttribute(new Float32Array(maxCars*2),2).setUsage(T.DynamicDrawUsage))
      detailed[index]=batch(g.name,g,finishPaint,maxCars)
    }
    return detailed[index]
  }
  const fabric=surface(true,night)
  fabric.roughness=.86
  const bodies=batch('Pedestrians',torso(),fabric,maxPeople)
  const limbs=batch('Limbs',limb(),cloth,maxPeople*10)
  const feet=batch('Shoes',footwear(),fabric,maxPeople*2)
  const shadows=batch('Contact',new T.PlaneGeometry(1,1).rotateX(-Math.PI/2),contact(),maxCars+maxPeople)
  const glow=lights(maxCars,night)
  const lamps=batch('VehicleLight',glow.data,glow.material,maxCars)
  lamps.renderOrder=1
  function write(mesh,index,colour,fade){
    mesh.setMatrixAt(index,matrix)
    if(colour)mesh.setColorAt(index,colour)
    mesh.geometry.attributes.visibility.setX(index,T.MathUtils.clamp(fade,0,1))
  }
  function publish(mesh,count){
    mesh.visible=count>0
    mesh.count=count
    if(!count)return
    for(const a of [mesh.instanceMatrix,mesh.instanceColor,mesh.geometry.attributes.visibility,mesh.geometry.attributes.optics,mesh.geometry.attributes.roll,mesh.geometry.attributes.driving]){
      if(!a)continue
      a.clearUpdateRanges()
      a.addUpdateRange(0,count*a.itemSize)
      a.needsUpdate=true
    }
  }

  // Stable API slots let the caller re-order, drop, or reuse any actor each
  // frame. Compact cars by model only at submission, using the live prefix.
  const slots=new Float64Array(maxCars*13)
  const bank=new T.Euler()
  function car(i,x,y,z,yaw,type,colorIndex,fade=1,grade=0,crossfall=0,travel=null,braking=0,indicator=0,gradeBody=false){
    const j=i*13
    slots[j]=x;slots[j+1]=y;slots[j+2]=z;slots[j+3]=yaw
    slots[j+4]=type;slots[j+5]=colorIndex;slots[j+6]=fade;slots[j+7]=grade;slots[j+8]=crossfall;slots[j+9]=travel??-1
    slots[j+10]=braking;slots[j+11]=indicator;slots[j+12]=gradeBody?1:0
  }
  function person(i,x,y,z,yaw,phase,colorIndex,fade=1,look=null,detail=0,shadowSlot=i,motion=1){
    const c=Math.cos(yaw),s=Math.sin(yaw)
    const colour=Math.abs(Math.trunc(colorIndex))
    const jacket=look?.jacket??coats[colour%coats.length],pants=look?.trousers??trousers[colour%trousers.length]
    // Both detail levels share the same moving contact. Submit the far
    // body only when the complementary coverage has pixels to draw.
    matrix.makeScale(.61,1,.78).setPosition(x,y+.023,z)
    write(shadows,shadowSlot,null,fade*.72)
    fade*=1-detail
    if(!fade)return
    const p=((phase/Math.PI)%2+2)%2
    const t=p%1, support=(.315-.63*t)*motion
    const swing=-.315*Math.cos(Math.PI*t)*motion,lift=.115*Math.sin(Math.PI*t)**2*motion
    // A planted heel moves backwards at walking speed. Keep the supporting
    // leg just shy of full extension and solve both knees analytically.
    const hip=.081+Math.sqrt(.887**2-(.315*Math.cos(Math.PI*t)*motion)**2)
    const twist=-.065*Math.cos(phase)*motion
    matrix.makeRotationY(yaw+twist).setPosition(x,y+hip,z)
    write(bodies,i,jacket,fade)
    for(let side=0;side<2;side++){
      const sign=side*2-1, planted=side===Math.floor(p)
      const ankleZ=planted?support:swing,ankleY=.081+(planted?0:lift)
      const drop=hip-ankleY,span=Math.hypot(drop,ankleZ)
      const bend=Math.sqrt(Math.max(0,.447**2-span**2/4))/span
      const kneeY=(hip+ankleY)*.5+ankleZ*bend,kneeZ=ankleZ*.5+drop*bend
      const u=.086*sign,shoulder=.189*sign,j=10*i+side*5
      function segment(k,dx,y0,z0,y1,z1,r,colour){
        const dy=y1-y0,dz=z1-z0,scale=r/Math.hypot(dy,dz),mid=(z1+z0)*.5
        // Local +Y of the sleeve or trouser leg follows the joint-to-joint vector.
        matrix.set(c*r,s*dz,s*dy*scale,x+c*dx+s*mid,
          0,dy,-dz*scale,y+(y0+y1)*.5,
          -s*r,c*dz,c*dy*scale,z-s*dx+c*mid,0,0,0,1)
        write(limbs,j+k,colour,fade)
      }
      segment(0,u,hip,0,kneeY,kneeZ,.087,pants)
      segment(1,u,kneeY,kneeZ,ankleY,ankleZ,.068,pants)
      const a=sign*.33*Math.cos(phase-.17)*motion-.135,b=a+.2+.16*motion+.055*Math.sin(phase*2)*motion
      const shoulderZ=.03-shoulder*Math.sin(twist)
      const elbowY=hip+.39-.291*Math.cos(a),elbowZ=shoulderZ+.291*Math.sin(a)
      const wristY=elbowY-.24*Math.cos(b),wristZ=elbowZ+.24*Math.sin(b)
      segment(2,shoulder,hip+.39,shoulderZ,elbowY,elbowZ,.063,jacket)
      segment(3,shoulder,elbowY,elbowZ,wristY,wristZ,.053,jacket)
      segment(4,shoulder,wristY,wristZ,wristY-.118*Math.cos(b),wristZ+.118*Math.sin(b),.036,look?.hands??skin)
      // The swing shoe rolls through toe-off and levels before heel strike.
      const pitch=planted?0:lift*3.9*Math.cos(Math.PI*t)
      const st=Math.sin(pitch),ct=Math.cos(pitch)
      matrix.set(c,s*st,s*ct,x+c*u+s*(ankleZ+.048),
        0,ct,-st,y+ankleY-.034,
        -s,c*st,c*ct,z-s*u+c*(ankleZ+.048),0,0,0,1)
      write(feet,2*i+side,shoe,fade)
    }
  }
  const sizes=[new T.Vector3(2.21,1,4.92),new T.Vector3(2.24,1,5.02),new T.Vector3(2.98,1,11.05)]
  const counts=[0,0,0]
  function finish(numCars,numPeople,contacts=numPeople){
    if(numCars>maxCars||contacts<numPeople||contacts>maxPeople||numCars<0||numPeople<0)throw new RangeError('Actor count outside instance capacity')
    counts.fill(0)
    used.fill(0)
    for(let i=0;i<numCars;i++){
      const j=i*13,kind=slots[j+4],palette=kind===2?buses:paints
      const colour=palette[Math.abs(Math.trunc(slots[j+5]))%palette.length]
      // +Z points forward and local +X is the left of the travelling car.
      // Bank the whole body on the superelevated carriageway, including
      // headlamps and contact shadows, without tilting existing ground cars.
      const tilt=slots[j+8],graded=tilt!==0||slots[j+12]===1
      if(graded)matrix.makeRotationFromEuler(bank.set(-Math.atan(slots[j+7]),slots[j+3],Math.atan(tilt),'YXZ'))
      else matrix.makeRotationY(slots[j+3])
      matrix.setPosition(slots[j],slots[j+1],slots[j+2])
      const distance=slots[j+9]
      if(kind!==2&&distance>=0){
        // Colour belongs to the vehicle, including terminal handover. Avoid
        // modulo three on the raw ID, since the SUV flag already uses it.
        const brand=Math.floor(Math.abs(slots[j+5])/3)%3
        const index=2*brand+kind,mesh=variant(index),slot=used[index]++
        const r=kind?.35:.318
        mesh.geometry.attributes.roll.setXY(slot,(distance/r)%(Math.PI*2),r)
        mesh.geometry.attributes.driving.setXY(slot,slots[j+10],slots[j+11])
        write(mesh,slot,colour,slots[j+6])
      }else{
        cars[kind].geometry.attributes.driving.setXY(counts[kind],slots[j+10],slots[j+11])
        write(cars[kind],counts[kind]++,colour,slots[j+6])
      }
      if(night.value>0){
        const [width,length,height]=cars[kind].geometry.userData.optics
        // Banked decks and observation cars already incline the lamp matrix.
        glow.optics.setXYZW(i,width,length,height,graded?0:slots[j+7])
        write(lamps,i,null,slots[j+6])
      }
      matrix.scale(sizes[kind])
      matrix.elements[13]+=.026
      write(shadows,contacts+i,null,slots[j+6])
    }
    for(let k=0;k<3;k++)publish(cars[k],counts[k])
    detailed.forEach((mesh,i)=>publish(mesh,used[i]))
    publish(bodies,numPeople)
    publish(limbs,10*numPeople)
    publish(feet,2*numPeople)
    publish(shadows,numCars+contacts)
    publish(lamps,night.value>0?numCars:0)
  }
  return {group,car,person,finish,probe}
}
