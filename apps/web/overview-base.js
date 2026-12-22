import * as T from 'three'

// A display plinth in the Ground mesh's Y-up coordinates. Only the rectangular
// survey cut gets sides, never interior holes such as the sunken courtyards.
export function overviewBase(ground){
  const group=new T.Group()
  group.name='OverviewBase'
  const p=ground.geometry.getAttribute('position')
  const {min,max}=new T.Box3().setFromBufferAttribute(p)
  const bottom=Math.min(-24,min.y-8)
  const north=new Map(), east=new Map(), south=new Map(), west=new Map()
  // UV and normal splits duplicate edge vertices in the exported GLB.
  for(let i=0;i<p.count;i++){
    const x=p.getX(i),z=p.getZ(i)
    if(z===min.z)north.set(x,i)
    if(x===max.x)east.set(z,i)
    if(z===max.z)south.set(x,i)
    if(x===min.x)west.set(z,i)
  }

  const positions=[],colors=[],indices=[]
  function side(edge,order,tint){
    const top=new T.Color(tint),base=top.clone().multiplyScalar(.79)
    let previous
    for(const [,i] of [...edge].sort(([a],[b])=>order*(a-b))){
      const j=positions.length/3
      positions.push(p.getX(i),p.getY(i),p.getZ(i),p.getX(i),bottom,p.getZ(i))
      colors.push(top.r,top.g,top.b,base.r,base.g,base.b)
      if(previous!==undefined)indices.push(previous,j,j+1,previous,j+1,previous+1)
      previous=j
    }
  }
  // Walk clockwise, duplicating corners to keep the four faces distinct.
  side(north,1,0xb5bfc6)
  side(east,1,0xaab6be)
  side(south,-1,0xc8d0d5)
  side(west,-1,0xd1d8dc)
  const slab=new T.BufferGeometry()
  slab.setAttribute('position',new T.Float32BufferAttribute(positions,3))
  slab.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  slab.setIndex(indices)
  const sides=new T.Mesh(slab,new T.MeshBasicMaterial({vertexColors:true,toneMapped:false}))

  // A narrow contact shadow and a softer lobe away from the sun (-X,+Y,+Z).
  // Analytic falloff keeps the edge smooth at all zoom levels without a texture.
  const w=max.x-min.x,d=max.z-min.z
  const shadow=new T.Mesh(new T.PlaneGeometry(w+160,d+160),new T.ShaderMaterial({
    transparent:true,depthWrite:false,toneMapped:false,
    uniforms:{halfSize:{value:new T.Vector2(w/2,d/2)},ink:{value:new T.Color(0x32465a)}},
    vertexShader:`
      varying vec2 point;
      void main(){
        point=position.xy;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`
      varying vec2 point;
      uniform vec2 halfSize;
      uniform vec3 ink;
      void main(){
        vec2 border=abs(point)-halfSize;
        if(max(border.x,border.y)<0.)discard;
        float contact=length(max(border,0.));
        vec2 q=abs(point-vec2(15.,8.))-halfSize;
        float dist=length(max(q,0.))+min(max(q.x,q.y),0.);
        float shade=.17*exp(-contact*.11)+.19*(1.-smoothstep(-31.,58.,dist));
        gl_FragColor=vec4(ink,shade);
        #include <colorspace_fragment>
      }`
  }))
  shadow.rotation.x=-Math.PI/2
  shadow.position.set((min.x+max.x)/2,bottom,(min.z+max.z)/2)
  sides.raycast=shadow.raycast=()=>{}
  group.add(sides,shadow)
  return group
}
