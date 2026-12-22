import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

// The model is a stylisation of the existing forest proxy, not an inventory
// of individual trees. All measurements below use Y-up local GLB metres.
const greens=[0x456a42,0x53784b,0x668542,0x7e934b,0x365f42].map(c=>new T.Color(c))
const bark=new T.Color(0x574336)
const step=Math.PI/5

function builder(){
  const pos=[],rgb=[],indices=[]
  function point(x,y,z,color,gain=1){
    pos.push(x,y,z)
    rgb.push(color.r*gain,color.g*gain,color.b*gain)
    return pos.length/3-1
  }
  function finish(){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3))
    g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
    g.setIndex(indices)
    g.computeVertexNormals()
    return g
  }
  return {point,indices,finish}
}

// A shaded inner crown, its axis and five forks. Align the tip with the offset
// in Blender daylight.crown. The outer sprays mask the ends of the branches.
function core(){
  const {point,indices,finish}=builder()
  const white=new T.Color()
  const low=point(0,.135,0,white,.28)
  for(let k=0;k<10;k++){
    const a=k*step,r=k%2?.57:.62
    point(Math.cos(a)*r,k%2?.811:.316,-Math.sin(a)*r,white,k%2?.92:.43)
  }
  const tip=point(.12,1,.09,white,1.16)
  for(let i=0;i<10;i+=2){
    const a=1+i,b=a+1,c=1+(i+2)%10,d=c+1
    indices.push(low,c,a, a,c,b, b,c,d, b,d,tip)
  }
  const root=point(0,0,0,bark)
  const top=point(0,.53,0,bark)
  for(let k=0;k<5;k++){
    const a=k*2*step,b=a+2*step
    const t=point(.042*Math.cos(a),.121,-.042*Math.sin(a),bark)
    const r=point(.042*Math.cos(b),.121,-.042*Math.sin(b),bark)
    indices.push(root,r,t,t,r,top)
    const end=point(.46*Math.cos(a),.325,-.46*Math.sin(a),bark)
    const u=point(-.028*Math.sin(a),.095,-.028*Math.cos(a),bark)
    const v=point(.028*Math.sin(a),.095,.028*Math.cos(a),bark)
    const w=point(0,.156,0,bark)
    indices.push(u,v,end,v,w,end,w,u,end)
  }
  return finish()
}

// The first vertex is the original outer sample. Offset the two poles and
// vary the equator to avoid repeating angular facets along the woodland edge.
function spray(){
  const {point,indices,finish}=builder()
  const white=new T.Color()
  point(1,0,0,white,1.09)
  point(.32,.161,-.97,white,1)
  point(-.87,-.127,-.62,white,.68)
  point(-.79,.114,.68,white,.7)
  point(.238,-.167,.973,white,.94)
  const lo=point(-.095,-.9,.08,white,.57),hi=point(.082,1,-.109,white,1.23)
  for(let i=0;i<5;i++)indices.push(lo,(i+1)%5,i,i,(i+1)%5,hi)
  return finish()
}

function foliage(){
  const material=new T.MeshLambertMaterial({vertexColors:true})
  material.customProgramCacheKey=()=>'overview-crown'
  material.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 treePoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      vec4 treeLocal=vec4(position,1.);
      #ifdef USE_INSTANCING
        treeLocal=instanceMatrix*treeLocal;
      #endif
      treePoint=(modelMatrix*treeLocal).xyz;
    `)
    shader.fragmentShader=`
      varying vec3 treePoint;
      float leafHash(vec2 p){
        vec3 u=fract(p.xyx*vec3(.1031,.103,.0973));
        u+=dot(u,u.yzx+33.33);
        return fract((u.x+u.y)*u.z);
      }
      float leafGrain(vec2 p){
        vec2 i=floor(p),f=fract(p);
        f=f*f*(3.-2.*f);
        return mix(mix(leafHash(i),leafHash(i+vec2(1.,0.)),f.x),
                   mix(leafHash(i+vec2(0.,1.)),leafHash(i+1.),f.x),f.y)-.5;
      }
    `+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec2 pt=treePoint.xz+treePoint.y*vec2(.607,.439);
      float pixel=length(fwidth(treePoint));
      float detail=1.-smoothstep(.07,.64,pixel);
      float clump=leafGrain(pt*.71);
      float twig=leafGrain(pt*2.47);
      float leaf=leafGrain(pt*6.57);
      // Keep the edge anchored to the model. Fade sub-pixel holes on zoom-out.
      float edge=1.-smoothstep(.08,.56,abs(normalize(vNormal).z));
      if(detail*edge*(.48+.55*twig+.69*leaf)>.52)discard;
      float light=.76*clump+(.26+.6*detail)*twig+.79*detail*leaf;
      diffuseColor.rgb*=max(.26,1.+light)*vec3(1.+.22*clump,1.,1.-.27*clump);
    `)
  }
  return material
}

function branchMatrix(out,x,y,z,dx,dz,h){
  out.set(.48*dx,0,-.605*dz,x+.52*dx,
          0,h,0,y,
          .48*dz,0,.605*dx,z+.52*dz,0,0,0,1)
  return out
}

// Optional matching profile for an independently placed instance layer.
// Local base (0,0,0), unit height and radius. One draw with RGB multipliers.
export function crownModel(){
  const branches=[core()],leaf=spray(),m=new T.Matrix4()
  for(let k=0;k<10;k++){
    const a=k*step,r=1-.085*Math.sin(k*2.18)**2
    const b=leaf.clone().applyMatrix4(branchMatrix(m,0,k%2?.694:.352,0,r*Math.cos(a),-r*Math.sin(a),.29))
    branches.push(b)
  }
  const geometry=mergeGeometries(branches)
  const c=geometry.attributes.color
  for(let i=0;i<c.count;i++){
    // The bark on the trunk has already been coloured.
    if(c.getX(i)!==c.getY(i))continue
    const tint=greens[1]
    c.setXYZ(i,c.getX(i)*tint.r,c.getY(i)*tint.g,c.getZ(i)*tint.b)
  }
  return {geometry,material:foliage()}
}

export function overviewCrowns(objects){
  const originals=greens.map((_,i)=>objects.get('Canopy_Leaf'+i))
  const identity=new T.Matrix4()
  let count=0
  for(const obj of originals){
    if(!obj?.isMesh||obj.userData.layer!=='Canopy'||!obj.matrixWorld.equals(identity))return null
    const {index,attributes:{position}}=obj.geometry
    if(!index?.count||index.count%60||position?.itemSize!==3)return null
    count+=index.count/60
  }
  const trunk=core(),leaf=spray()
  if(count*(trunk.index.count+10*leaf.index.count)>800000*3)return null
  const group=new T.Group(),material=foliage()
  function batch(geometry,n,name){
    const mesh=new T.InstancedMesh(geometry,material,n)
    mesh.name=name
    mesh.raycast=()=>{}
    mesh.castShadow=mesh.receiveShadow=true
    group.add(mesh)
    return mesh
  }
  group.name='OverviewCrowns'
  const centers=batch(trunk,count,'CrownCore'),sprays=batch(leaf,10*count,'CrownSprays')
  const m=new T.Matrix4(),color=new T.Color()
  const points=Array.from({length:12},()=>new T.Vector3())
  const uses=new Uint8Array(12)
  let tree=0
  for(const [species,obj] of originals.entries()){
    const {index,attributes:{position:p}}=obj.geometry
    for(let start=0;start<index.count;start+=60){
      // Weld UV/normal splits only within one contiguous Blender crown.
      let n=0
      uses.fill(0)
      for(let k=start;k<start+60;k++){
        const i=index.getX(k),x=p.getX(i),y=p.getY(i),z=p.getZ(i)
        let j=0
        while(j<n&&(points[j].x!==x||points[j].y!==y||points[j].z!==z))j++
        if(j===12)return null
        if(j===n)points[n++].set(x,y,z)
        uses[j]++
      }
      if(n!==12||uses.some(u=>u!==5))return null
      points.sort((a,b)=>a.y-b.y)
      const root=points[0],tip=points[11],height=tip.y-root.y
      const radius=Math.hypot(tip.x-root.x,tip.z-root.z)/.15
      if(!(radius>4.6&&radius<8.3&&height>6&&height<21))return null
      const tint=greens[species],gain=.92+.105*Math.sin(root.x*.37+root.z*.26)
      centers.setMatrixAt(tree,m.makeScale(radius,height,radius).setPosition(root))
      centers.setColorAt(tree,color.copy(tint).multiplyScalar(gain))
      for(let k=0;k<10;k++){
        const v=points[k+1],dx=v.x-root.x,dz=v.z-root.z
        const span=Math.hypot(dx,dz)/radius,level=(v.y-root.y)/height
        const upper=k>=5
        if(!(span>.78&&span<1.1&&level>(upper?.66:.19)&&level<(upper?.81:.34)))return null
        const h=height*Math.min(.288,level*.90,(1-level)*.94)
        sprays.setMatrixAt(tree*10+k,branchMatrix(m,root.x,v.y,root.z,dx,dz,h))
        const value=(upper?1.03:.76)+.103*Math.sin(v.x*1.83-v.z*2.1)
        sprays.setColorAt(tree*10+k,color.copy(tint).multiplyScalar(gain*value))
      }
      tree++
    }
  }
  return {group,originals,centers,sprays}
}
