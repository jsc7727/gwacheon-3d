import * as T from 'three'
import signals from './traffic-signals.json' with {type:'json'}
import {signalState} from './traffic-cycle.js'

// GLB +X east, +Y up, -Z north. Lens centres are relative to the original
// _housing frame in apps/blender/signals.py. The left-arrow pod is used
// only in the isolated turn study, never in the ordinary traffic cycle.
function optics(head){
  const walk=head.type==='pedestrian'
  const bearing=head.facing*Math.PI/180
  const nx=Math.sin(bearing),nz=-Math.cos(bearing)
  const inset=walk?.116:.105
  const slots=walk?['red','green']:head.lenses===4?['red','yellow',null,'green']:['red','yellow','green']
  return slots.flatMap((colour,i)=>{
    if(!colour)return []
    const x=walk?0:.424*(i-(slots.length-1)/2)
    const y=walk?.197-.394*i:0
    const mat=head.state===colour?(colour==='red'?'StopLight':'GoLight'):
      walk?'Graphite':({red:'Crimson',yellow:'Yellow',green:'Green'})[colour]
    return [{head,colour,walk,mat,nx,nz,x:head.x+nz*x+nx*inset,
      y:head.z+y,z:-head.y-nx*x+nz*inset,faces:[]}]
  })
}

// Copy the actual round diffusers and the front triangles of both pedestrian
// pictograms. Use a short local search so we never copy yellow poles, push
// buttons, visor frames or the standing figure's reverse face into a light.
function collect(objects,lenses){
  const groups=new Map()
  for(const lens of lenses){
    if(!groups.has(lens.mat))groups.set(lens.mat,new Map())
    const bucket=groups.get(lens.mat)
    for(let x=Math.floor(lens.x-.16);x<=lens.x+.16;x++){
      for(let z=Math.floor(lens.z-.16);z<=lens.z+.16;z++){
        const key=x*4096+z
        if(!bucket.has(key))bucket.set(key,[])
        bucket.get(key).push(lens)
      }
    }
  }
  for(const [name,buckets] of groups){
    const mesh=objects.get('Signals_'+name)
    if(mesh?.userData.layer!=='Signals'||mesh.material.name!==name)return false
    const {index,attributes:{position:p}}=mesh.geometry
    for(let j=0;j<index.count;j+=3){
      const a=index.getX(j)
      const nearby=buckets.get(Math.floor(p.getX(a))*4096+Math.floor(p.getZ(a)))
      if(!nearby)continue
      for(const l of nearby){
        const onPlane=i=>{
          const x=p.getX(i)-l.x,y=p.getY(i)-l.y,z=p.getZ(i)-l.z
          return Math.abs(x*l.nx+z*l.nz)<.001&&x*x+y*y+z*z<.159*.159
        }
        if(!onPlane(a))continue
        const b=index.getX(j+1),c=index.getX(j+2)
        if(!onPlane(b)||!onPlane(c))continue
        for(const i of [a,b,c])l.faces.push(p.getX(i),p.getY(i),p.getZ(i))
        break
      }
    }
  }
  return lenses.every(l=>l.faces.length===9*(l.walk?(l.colour==='red'?25:33):18))
}

const switchboard=`
  uniform highp sampler2D states;
  uniform float night;
  uniform int leftLens;
  uniform vec3 leftOffset;
  varying vec3 lamp;
  vec3 shown(int i){
    int c=int(texelFetch(states,ivec2(i,0),0).r*255.+.5);
    if(c==1)return vec3(1.,.026,.009);
    if(c==2)return vec3(1.,.49,.006);
    if(c==3)return vec3(.008,1.,.23);
    return vec3(0.);
  }
`
function emitters(lenses,uniforms){
  const positions=[],ids=[],local=[]
  lenses.forEach((l,id)=>{
    for(let i=0;i<l.faces.length;i+=3){
      const x=l.faces[i],y=l.faces[i+1],z=l.faces[i+2]
      // Raise the coloured face above the inactive diffuser and old LED dots.
      const lift=l.walk?.002:.006
      positions.push(x+l.nx*lift,y,z+l.nz*lift)
      local.push((x-l.x)*l.nz-(z-l.z)*l.nx,y-l.y,l.walk?0:1)
      ids.push(id)
    }
  })
  const surface=new T.BufferGeometry()
  surface.setAttribute('position',new T.Float32BufferAttribute(positions,3))
  surface.setAttribute('lens',new T.Float32BufferAttribute(ids,1))
  surface.setAttribute('optic',new T.Float32BufferAttribute(local,3))
  const mat=new T.ShaderMaterial({
    uniforms,depthWrite:false,toneMapped:false,
    vertexShader:switchboard+`
      attribute float lens;
      attribute vec3 optic;
      varying vec3 coord;
      void main(){
        lamp=shown(int(lens));
        coord=optic;
        vec3 pos=position;
        if(int(lens)==leftLens){
          pos+=leftOffset;
          coord.z=2.;
        }
        gl_Position=lamp.r>0.?projectionMatrix*modelViewMatrix*vec4(pos,1.):vec4(2.,2.,2.,1.);
      }`,
    fragmentShader:`
      varying vec3 lamp,coord;
      void main(){
        vec2 grid=coord.xy/.038;
        float detail=1.-smoothstep(.12,.9,length(fwidth(grid)));
        // Match the seven-point arrow of the existing Graphite face.
        if(coord.z>1.5){
          float x=coord.x,y=abs(coord.y);
          if(x<-.121||x>.100||y>(x<-.025?.091*(x+.121)/.096:.036))discard;
        }
        float led=(1.-smoothstep(.07,.18,length(fract(grid+.5)-.5)))*detail*min(1.,coord.z);
        gl_FragColor=vec4(mix(lamp,vec3(1.),.61*led),1.);
        #include <colorspace_fragment>
      }`
  })
  return new T.Mesh(surface,mat)
}

// One depth-tested batch for low-intensity scattering, centred on the lit
// lens. Fade on oblique views, completely suppress behind the signal face.
function halos(lenses,uniforms){
  const m=new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,blending:T.AdditiveBlending,toneMapped:false,
    vertexShader:switchboard+`
      uniform float viewportWidth;
      varying vec2 uvGlow;
      varying float strength;
      void main(){
        lamp=shown(gl_InstanceID);
        uvGlow=position.xy*2.;
        vec4 centre=instanceMatrix[3];
        if(gl_InstanceID==leftLens)centre.xyz+=leftOffset;
        vec4 eye=modelViewMatrix*centre;
        vec3 n=mat3(modelViewMatrix)*instanceMatrix[2].xyz;
        bool ortho=projectionMatrix[3][3]>0.;
        float facing=ortho?n.z:dot(n,normalize(-eye.xyz));
        float pixel=2.*(ortho?1.:max(0.,-eye.z))/(projectionMatrix[0][0]*viewportWidth);
        float farView=smoothstep(.045,.27,pixel);
        strength=smoothstep(.00,.42,facing)*(.16+.46*night+.76*farView);
        eye.xy+=uvGlow*clamp(3.9*pixel,.32+night*.14,4.);
        gl_Position=lamp.r>0.&&strength>0.?projectionMatrix*eye:vec4(2.,2.,2.,1.);
      }`,
    fragmentShader:`
      varying vec2 uvGlow;
      varying float strength;
      varying vec3 lamp;
      void main(){
        float r=dot(uvGlow,uvGlow);
        float light=.59*exp(-21.*r)+.16*exp(-5.6*r);
        gl_FragColor=vec4(lamp,strength*light);
        #include <colorspace_fragment>
      }`
  })
  const mesh=new T.InstancedMesh(new T.PlaneGeometry(),m,lenses.length)
  const matrix=new T.Matrix4()
  lenses.forEach(({x,y,z,nx,nz},i)=>{
    matrix.makeRotationY(Math.atan2(nx,nz)).setPosition(x+.014*nx,y,z+.014*nz)
    mesh.setMatrixAt(i,matrix)
  })
  mesh.frustumCulled=false
  return mesh
}

export function createSignalLights(objects){
  const lenses=signals.heads.flatMap(optics)
  // Only these four dedicated meshes carry a permanently lit face or its
  // highlights. All other optics have dark masks and narrow coloured rims.
  const fixed=['StopLight','GoLight','Light','Lime'].map(name=>objects.get('Signals_'+name))
  if(fixed.some(o=>o?.userData.layer!=='Signals')||!collect(objects,lenses)){
    console.warn('Signal optics differ from the map; retaining original heads')
    return {changes:[],enabled:()=>false,render:()=>0}
  }
  const changes=fixed.map(o=>{
    const dark=o.material.clone()
    dark.color.setHex(0x172127)
    dark.emissive.setHex(0)
    dark.emissiveIntensity=0
    return [o,o.material,dark]
  })
  const codes=new Uint8Array(lenses.length)
  const states=new T.DataTexture(codes,codes.length,1,T.RedFormat)
  states.needsUpdate=true
  const uniforms={states:{value:states},night:{value:0},viewportWidth:{value:1},
    leftLens:{value:-1},leftOffset:{value:new T.Vector3()}}
  const scene=new T.Scene()
  scene.add(emitters(lenses,uniforms),halos(lenses,uniforms))
  for(const child of scene.children)child.raycast=()=>{}
  // Heads looking down the same approach share one simulated controller.
  // Upload the one-byte-per-lens table only when an aspect actually changes.
  const channels=new Map()
  lenses.forEach((lens,i)=>{
    const h=lens.head,key=h.phase===-2?h.id:h.junction+'/'+h.phase
    if(!channels.has(key))channels.set(key,{head:h,slots:[]})
    channels.get(key).slots.push(i)
  })
  const enabled=layers=>layers?.has('Detail')&&layers.has('Signals')&&!layers.has('ViaductOnly')
  // The reviewed J06 approach has a dedicated four-lens unit. Concurrent
  // through traffic retains its round green during the optional map turn.
  const north=lenses.find(l=>l.head.id==='J06-v1'&&l.head.lenses===4&&l.colour==='green')
  let concurrent
  function render(renderer,camera,time,layers,night=0,override=null,ambientLeft=false){
    if(!enabled(layers))return 0
    let changed=false,count=0
    uniforms.leftLens.value=-1
    for(const {head,slots} of channels.values()){
      const study=override&&override.junction===head.junction
      let lit=head.state
      if(study){
        lit=head.type==='pedestrian'?override.walk:'red'
        if(lit==='flash')lit=(override.flashOn??(time%1<.5))?'green':null
      }else if(head.phase!==-2){
        const state=signalState(time,head.junction,head.phase)
        lit=head.type==='pedestrian'?state.walk:state.light
        if(lit==='flash')lit=state.flashOn?'green':null
      }
      for(const i of slots){
        const lens=lenses[i]
        // A phase normally includes opposite directions. Release only the
        // single head facing the observed arrival, and only on pedestrian red.
        const selected=study&&!lens.walk&&lens.head.id===override.head&&override.walk==='red'
        const aspect=selected?override.light:lit
        const code=aspect!==lens.colour?0:aspect==='red'?1:aspect==='yellow'?2:3
        if(selected&&code===3&&override.turn==='left'&&lens.head.lenses===4){
          // Move the green emitter AND halo one pod left. The existing
          // arrow is at depth .113, 2 mm in front of our usual .111 face.
          uniforms.leftLens.value=i
          uniforms.leftOffset.value.set(-.424*lens.nz+.004*lens.nx,0,.424*lens.nx+.004*lens.nz)
        }
        if(code)count++
        if(codes[i]!==code){codes[i]=code;changed=true}
      }
    }
    const both=ambientLeft&&!override&&north&&codes[lenses.indexOf(north)]===3
    if(both&&!concurrent){
      const {nx,nz,x,y,z}=north
      const shape=new T.Shape([[-.121,0],[-.025,-.091],[-.025,-.036],[.1,-.036],[.1,.036],[-.025,.036],[-.025,.091]]
        .map(([a,b])=>new T.Vector2(a,b)))
      concurrent=new T.Mesh(new T.ShapeGeometry(shape),new T.MeshBasicMaterial({
        color:new T.Color(.008,1,.23),toneMapped:false,depthWrite:false
      }))
      concurrent.rotation.y=Math.atan2(nx,nz)
      concurrent.position.set(x-.424*nz+.01*nx,y,z+.424*nx+.01*nz)
      scene.add(concurrent)
    }
    if(concurrent)concurrent.visible=!!both
    if(changed)states.needsUpdate=true
    uniforms.night.value=night
    uniforms.viewportWidth.value=renderer.domElement.width
    const auto=renderer.autoClear
    try{
      renderer.autoClear=false
      renderer.render(scene,camera)
    }finally{renderer.autoClear=auto}
    return count
  }
  return {changes,enabled,render}
}
