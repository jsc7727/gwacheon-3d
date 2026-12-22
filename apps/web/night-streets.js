import * as T from 'three'

// Map-only effects. The light positions come from the exported survey lamps,
// including the existing exclusions. Colour, falloff and switch-on are illustrative.
export function streetLightKey(obj){
  const key=obj.name
  if(obj.userData?.buildingId||obj.userData?.ranges)return null
  if(key==='Lamps_Light'&&obj.userData?.layer==='Lamps')return 'bulb'
  if(key==='Roads'||key==='RoadWidths'||/^(Road|Width)_(Cross|Curb|Paving|Concrete|Stripe|Dash|Frame|Yellow)$/.test(key))return 'street'
  if(/^(Ground|Park|Forest|Garden_(Plaza|Walk|Lawn)|GardenGround_(Lawn|Park|Paving|Walk|Plaza|Sand))$/.test(key))return 'verge'
  return null
}

// The crown in daylight.py has 20 triangles. Its lowest vertex is on the
// exact GIS axis, unlike its offset decorative tip. Match each to its pole.
function emitters(objects){
  const bulbs=objects.get('Lamps_Light'),poles=objects.get('Lamps_Lamp')
  const identity=new T.Matrix4()
  for(const obj of [bulbs,poles]){
    if(!obj?.isMesh||obj.userData.layer!=='Lamps'||!obj.matrixWorld.equals(identity)||
       !obj.geometry.index||obj.geometry.attributes.position?.itemSize!==3)return []
  }
  const head=bulbs.geometry,shaft=poles.geometry,n=head.index.count/60
  if(!Number.isInteger(n)||shaft.index.count!==n*30)return []
  const list=[]
  for(let id=0;id<n;id++){
    let floor=Infinity,top=-Infinity,low=Infinity,high=-Infinity,x,z
    for(let j=0;j<60;j++){
      const i=head.index.getX(60*id+j),p=head.attributes.position,y=p.getY(i)
      if(y<low){low=y;x=p.getX(i);z=p.getZ(i)}
      high=Math.max(high,y)
    }
    for(let j=0;j<30;j++){
      const i=shaft.index.getX(30*id+j),p=shaft.attributes.position,y=p.getY(i)
      if(Math.hypot(x-p.getX(i),z-p.getZ(i))>.13)return []
      floor=Math.min(floor,y)
      top=Math.max(top,y)
    }
    if(!(floor<low&&low<top&&top<high&&high-low<1))return []
    // Shafts extend 10 cm below their terrain sample.
    const y=(low+high)*.5
    list.push({x,y,z,height:y-(floor+.1)})
  }
  return list
}

// One 2 MiB linear field, computed once. Store irradiance and receiving
// elevation, so road meshes sample once, independently of the lamp count.
// Increasing image rows follow GLB +Z (south). DataTexture.flipY is false.
function irradiance(lights){
  const side=1024,pixels=new Uint8Array(side*side*2)
  for(const {x,y,z,height:h} of lights){
    const radius=h*3.4
    for(let v=Math.max(0,Math.floor((z-radius+side)/2));v<side&&2*v+1-side<z+radius;v++){
      for(let u=Math.max(0,Math.floor((x-radius+side)/2));u<side&&2*u+1-side<x+radius;u++){
        const dx=2*u+1-side-x,dz=2*v+1-side-z,d2=dx*dx+dz*dz
        if(d2>=radius*radius)continue
        const falloff=1-T.MathUtils.smoothstep(d2,.40*radius*radius,radius*radius)
        const lux=falloff*Math.pow(1+d2/(h*h),-1.5)
        const offset=2*(v*side+u)
        const total=pixels[offset]+lux*180
        // Store height from −32 to +64 m relative to the 55 m datum.
        const level=T.MathUtils.clamp((y-h+32)/96,0,1)*255
        pixels[offset+1]=Math.round((pixels[offset]*pixels[offset+1]+lux*180*level)/total)
        pixels[offset]=Math.min(255,Math.round(total))
      }
    }
  }
  const texture=new T.DataTexture(pixels,side,side,T.RGFormat)
  texture.magFilter=texture.minFilter=T.LinearFilter
  texture.needsUpdate=true
  return texture
}

const power=`
  uniform float gcLampNight, gcLampTwilight, gcLampLayer;
  float gcLampPower(){return gcLampLayer*clamp(gcLampNight+.52*gcLampTwilight,0.,1.);}
`

// One draw call for depth-tested, camera-facing glows. A small minimum
// angular diameter keeps a subpixel lamp legible at the district scale.
function haloes(lights,uniforms){
  const material=new T.ShaderMaterial({
    uniforms,transparent:true,blending:T.AdditiveBlending,depthWrite:false,depthTest:true,
    vertexShader:power+`
      varying vec2 lampUv;
      varying float lampStrength;
      void main(){
        lampStrength=gcLampPower();
        lampUv=position.xy*2.;
        vec4 view=modelViewMatrix*instanceMatrix*vec4(0.,0.,0.,1.);
        float span=2./projectionMatrix[0][0];
        view.xy+=lampUv*clamp(2.6,.0055*span,.018*span);
        gl_Position=lampStrength>0.?projectionMatrix*view:vec4(2.,2.,2.,1.);
      }`,
    fragmentShader:`
      varying vec2 lampUv;
      varying float lampStrength;
      void main(){
        float d=dot(lampUv,lampUv);
        float glow=.17*exp(-4.8*d)+.46*exp(-31.*d)+1.24*exp(-172.*d);
        gl_FragColor=vec4(vec3(1.,.55,.19)*glow*lampStrength,1.);
        #include <colorspace_fragment>
      }`
  })
  const mesh=new T.InstancedMesh(new T.PlaneGeometry(1,1),material,lights.length)
  mesh.name='OverviewLampGlow'
  const matrix=new T.Matrix4()
  lights.forEach(({x,y,z},i)=>mesh.setMatrixAt(i,matrix.makeTranslation(x,y,z)))
  mesh.frustumCulled=false
  mesh.raycast=()=>{}
  return mesh
}

function lighting(key){
  if(key==='bulb')return 'totalEmissiveRadiance+=vec3(2.5,1.66,.69)*gcLampPower();'
  return `
    if(gcLampPower()>0.){
      vec3 pos=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
      vec2 localLight=texture2D(gcStreetLux,pos.xz/2048.+.5).rg;
      float delta=abs(pos.y-(localLight.g*96.-32.));
      float level=1.-smoothstep(1.4,5.,delta);
      float reach=localLight.r*level*gcLampPower();
      vec3 surface=.26+1.27*min(diffuseColor.rgb,vec3(.56));
      totalEmissiveRadiance+=surface*vec3(.92,.535,.228)*reach*${key==='street'?'1.':'.58'};
    }
  `
}

export function nightStreets(objects,climate){
  const group=new T.Group()
  group.name='OverviewStreetLights'
  const lights=emitters(objects)
  if(!lights.length)return {group,apply:(_,m)=>m}
  const uniforms={gcLampNight:climate.night,gcLampTwilight:climate.twilight,gcLampLayer:climate.lamps}
  group.add(haloes(lights,uniforms))
  const field=irradiance(lights)
  const installed=new WeakSet()
  function apply(obj,material){
    const key=streetLightKey(obj)
    if(!key||!material.isMeshStandardMaterial||installed.has(material))return material
    const previous=material.onBeforeCompile,program=material.customProgramCacheKey()
    material.customProgramCacheKey=()=>program+'-night-streets-'+key
    material.onBeforeCompile=function(shader,renderer){
      previous.call(this,shader,renderer)
      Object.assign(shader.uniforms,uniforms)
      if(key!=='bulb')shader.uniforms.gcStreetLux={value:field}
      const anchor='#include <emissivemap_fragment>'
      shader.fragmentShader=power+(key==='bulb'?'':'uniform sampler2D gcStreetLux;\n')+
        shader.fragmentShader.replace(anchor,anchor+'\n'+lighting(key))
    }
    installed.add(material)
    material.needsUpdate=true
    return material
  }
  return {group,apply}
}
