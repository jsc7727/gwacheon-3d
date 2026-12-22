import * as T from 'three'

// A volume in world space. A stationary observer sees falling particles and
// camera moves reveal new ones at the edges rather than dragging a screen
// overlay. At district scale magnify the flakes and streaks with the view.
const vertex=`
  attribute vec4 samplePoint;
  uniform vec3 centre;
  uniform vec3 weather;
  uniform float seconds,extent,pixel;
  varying vec2 corner;
  varying float opacity,flake;
  void main(){
    float snow=weather.y;
    float rain=weather.x;
    flake=step(rain/(snow+rain+.00001),samplePoint.w);
    vec3 seed=samplePoint.xyz;
    float k=fract(seed.z*13.17+seed.x*53.31);
    float unit=max(1.,extent/137.);
    float t=seconds*(.87+.28*k);
    float sway=t*.97+seed.x*26.;
    vec3 velocity=mix(vec3(1.75,-11.8,.82),vec3(.54,-1.27,.22),flake);
    vec3 wind=velocity*t+flake*vec3(.48*sin(sway),.14*sin(1.3*sway),.33*cos(sway));
    vec3 local=mod(seed*extent+wind*unit-centre,extent)-.5*extent;
    float edge=1.-smoothstep(.39,.50,max(max(abs(local.x),abs(local.z)),abs(local.y))/extent);
    vec4 eye=viewMatrix*vec4(centre+local,1.);
    vec4 clip=projectionMatrix*eye;
    // Orient a drop by its projected velocity. The perspective term matters
    // when looking down or up, especially towards the vanishing point.
    vec4 speed=projectionMatrix*vec4(mat3(viewMatrix)*velocity,0.);
    vec2 travel=speed.xy-speed.w*clip.xy/max(.01,clip.w);
    travel.x*=projectionMatrix[1][1]/projectionMatrix[0][0];
    vec2 dir=travel/max(.001,length(travel));
    float metre=max(.00001,pixel*clip.w);
    float width=mix(max(.0032*unit,.73*metre),max((.021+.048*k)*unit,1.65*metre),flake);
    float height=mix(max((.20+.21*k)*unit,6.2*metre),width,flake);
    // Bound near flakes so they cannot obscure the street camera.
    width=min(width,metre*12.);
    height=min(height,metre*56.);
    corner=position.xy*2.;
    eye.xy+=vec2(dir.y,-dir.x)*width*position.x+dir*height*position.y;
    opacity=edge*mix(.37,.87,flake)*(.56+.44*k)*min(1.,rain+snow);
    opacity*=smoothstep(.64,2.7,-eye.z);
    gl_Position=opacity>.001?projectionMatrix*eye:vec4(2.,2.,2.,1.);
  }
`
const fragment=`
  uniform float dark;
  varying vec2 corner;
  varying float opacity,flake;
  void main(){
    float radial=max(0.,1.-dot(corner,corner));
    float line=(1.-.65*abs(corner.x))*(1.-.77*abs(corner.y));
    vec3 rgb=mix(vec3(.64,.77,.89),vec3(.97,.988,1.),flake);
    gl_FragColor=vec4(rgb*mix(1.,.58,dark),opacity*mix(line,radial,flake));
    #include <colorspace_fragment>
  }
`

function falling(uniforms,capacity){
  const g=new T.InstancedBufferGeometry()
  const plane=new T.PlaneGeometry()
  g.setAttribute('position',plane.attributes.position)
  g.setIndex(plane.index)
  const values=new Float32Array(capacity*4)
  let seed=7412
  for(let i=0;i<values.length;i++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0
    values[i]=seed/4294967296
  }
  g.setAttribute('samplePoint',new T.InstancedBufferAttribute(values,4))
  g.instanceCount=capacity
  const m=new T.ShaderMaterial({uniforms,vertexShader:vertex,fragmentShader:fragment,
    transparent:true,depthTest:true,depthWrite:false,toneMapped:false})
  const mesh=new T.Mesh(g,m)
  mesh.frustumCulled=false
  mesh.renderOrder=2
  mesh.name='WeatherVolume'
  mesh.raycast=()=>{}
  return mesh
}

// The flash of a droplet is restricted to actual wet triangles. The plate is
// never extended over dry channels, towpaths or the full Green Plaza basin.
function splashes(uniforms){
  return new T.ShaderMaterial({
    uniforms,transparent:true,depthTest:true,depthWrite:false,toneMapped:false,
    polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1,
    vertexShader:`
      varying vec2 patchUV;
      void main(){
        vec4 p=modelMatrix*vec4(position,1.);
        patchUV=p.xz*2.75;
        gl_Position=projectionMatrix*viewMatrix*p;
      }`,
    fragmentShader:`
      uniform float seconds,dark;
      uniform vec3 weather;
      varying vec2 patchUV;
      void main(){
        vec2 grid=floor(patchUV);
        vec3 a=fract(grid.xyx*vec3(.1031,.103,.0973));
        a+=dot(a,a.yzx+33.33);
        float seed=fract((a.x+a.y)*a.z);
        float age=fract(seconds*(1.4+.73*seed)+seed);
        vec2 q=fract(patchUV)-.5+.16*(a.xy-floor(a.xy)-.5);
        float d=length(q);
        float fw=length(fwidth(patchUV));
        float line=1.-smoothstep(.007,.024+.4*fw,abs(d-.32*age));
        float ring=line*(1.-age)*(1.-smoothstep(.055,.32,fw));
        gl_FragColor=vec4(vec3(.62,.79,.88),weather.x*ring*mix(.54,.21,dark));
        #include <colorspace_fragment>
      }`
  })
}

export function precipitation(env,objects){
  const compact=globalThis.matchMedia?.('(pointer: coarse)')?.matches
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches
  const capacity=compact?4800:9600
  const uniforms={
    weather:env.weather,dark:env.night,seconds:{value:0},
    centre:{value:new T.Vector3()},extent:{value:0},pixel:{value:0}
  }
  const scene=new T.Scene()
  const volume=falling(uniforms,capacity)
  scene.add(volume)
  const ripple=splashes(uniforms),sheets=[]
  for(const name of ['Water','GardenParts_Water']){
    const source=objects.get(name)
    if(!source)continue
    const visual=new T.Mesh(source.geometry,ripple)
    visual.name='Rain-'+name
    visual.matrixAutoUpdate=false
    visual.raycast=()=>{}
    sheets.push({source,visual})
    scene.add(visual)
  }
  function render(renderer,camera,time,focus,hiddenSheets){
    const {x:rain,y:snow}=env.weather.value
    if(!(rain||snow))return
    const matrix=camera.projectionMatrix.elements
    const span=Math.max(2/matrix[0],2/matrix[5])
    const ortho=camera.isOrthographicCamera
    const extent=ortho?Math.max(44,span*1.65):52
    const centre=uniforms.centre.value
    if(ortho)centre.copy(focus)
    else centre.copy(camera.position)
    uniforms.extent.value=extent
    uniforms.seconds.value=reduced?0:time
    uniforms.pixel.value=2/(matrix[0]*Math.max(1,renderer.domElement.width))
    volume.geometry.instanceCount=Math.round(capacity*(ortho?.52:1.)*(snow>rain?.64:1.))
    for(const {source,visual} of sheets){
      visual.visible=rain>0&&source.visible&&!hiddenSheets?.has(source)&&(!ortho||span<253)
      if(visual.visible){
        visual.matrix.copy(source.matrixWorld)
        visual.matrixWorldNeedsUpdate=true
      }
    }
    const auto=renderer.autoClear
    try{
      renderer.autoClear=false
      renderer.render(scene,camera)
    }finally{renderer.autoClear=auto}
  }
  function dispose(){
    // The water geometries belong to the GLB.
    volume.geometry.dispose()
    volume.material.dispose()
    ripple.dispose()
  }
  return {render,dispose}
}
