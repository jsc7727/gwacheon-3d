import * as T from 'three'

// The canopy and stem share a single instanced draw, including the ribs.
// Coordinates are relative to the hand, with Walker looking along local -Z.
const tones=[0x2e6983,0xc55547,0xf0b740,0x336d5d,0x494973,0xb67786,0xced4db,0x1c3347].map(c=>new T.Color(c))
function geometry(){
  const points=[],tints=[]
  const triangle=(a,b,c,t)=>{points.push(...a,...b,...c);tints.push(t,t,t)}
  const strip=(a,b,c,d,t)=>{triangle(a,b,c,t);triangle(a,c,d,t)}
  const tau=Math.PI*2
  for(let i=0;i<8;i++){
    const point=(r,f)=>{
      const theta=(i+f)*tau/8
      const edge=Math.cos(Math.PI/8)/Math.cos((f-.5)*Math.PI/4)
      const arc=Math.sin(Math.PI*f)
      return [Math.sin(theta)*.655*r*edge,1.18-r*r*.219-r*.06+.03*arc*r,Math.cos(theta)*.655*r*edge]
    }
    for(let j=0;j<5;j++)for(let k=0;k<4;k++){
      const r=j/5,s=(j+1)/5,u=k/4,v=(k+1)/4
      const a=point(r,u),b=point(s,u),c=point(s,v),d=point(r,v)
      const light=(i%2?.88:1)*(j===4?.82:1)
      triangle(a,b,c,light)
      if(j)triangle(a,c,d,light)
      if(j===4)strip(b,[b[0],b[1]-.018,b[2]],[c[0],c[1]-.018,c[2]],c,.43)
    }
    const pole=(y,r,j)=>[Math.cos(j*tau/8)*r,y,Math.sin(j*tau/8)*r]
    for(const [l,h,r,t] of [[-.108,.09,.018,.16],[.09,1.21,.0075,.45],[1.18,1.23,.014,.24]]){
      strip(pole(l,r,i),pole(l,r,i+1),pole(h,r,i+1),pole(h,r,i),t)
    }
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(points,3))
  const rgb=new Float32Array(tints.length*3)
  tints.forEach((t,i)=>rgb.fill(t,i*3,i*3+3))
  geo.setAttribute('color',new T.BufferAttribute(rgb,3))
  geo.computeVertexNormals()
  return geo
}
export function umbrellas(scene,size){
  const mesh=new T.InstancedMesh(geometry(),new T.MeshStandardMaterial({
    vertexColors:true,side:T.DoubleSide,roughness:.68
  }),size)
  mesh.name='RainUmbrellas'
  mesh.frustumCulled=false
  mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
  mesh.count=0
  mesh.visible=false
  const hand=new T.Vector3(),aim=new T.Vector3(),up=new T.Vector3(0,1,0)
  const pose=new T.Matrix4(),q=new T.Quaternion(),scale=new T.Vector3()
  function carry(group,style){
    // Leave the cardigan's shoulder strap and the briefcase hand free.
    const side=style===1?'L':'R',sign=side==='L'?-1:1
    group.getObjectByName('Upper'+side).rotation.set(.205,0,.056*sign)
    group.getObjectByName('Lower'+side).rotation.set(1.82,-sign*.15,-sign*.19)
  }
  function add(group,style,seed,world){
    if(mesh.count>=size)return
    const grip=group.getObjectByName(style===1?'LowerL':'LowerR')
    hand.set(0,-.306,-.027).applyMatrix4(grip.matrixWorld)
    aim.setFromMatrixPosition(group.getObjectByName('Head').matrixWorld)
    const s=world?world.getMaxScaleOnAxis():group.scale.y
    if(world){hand.applyMatrix4(world);aim.applyMatrix4(world)}
    aim.sub(hand)
    aim.set(aim.x*.64,1.06*s,aim.z*.65).normalize()
    q.setFromUnitVectors(up,aim)
    pose.compose(hand,q,scale.setScalar(s))
    mesh.setMatrixAt(mesh.count,pose)
    mesh.setColorAt(mesh.count,tones[Math.floor(seed*tones.length)%tones.length])
    mesh.count++
  }
  function end(){
    mesh.visible=mesh.count>0
    if(!mesh.visible)return
    if(!mesh.parent)scene.add(mesh)
    mesh.instanceMatrix.needsUpdate=true
    mesh.instanceColor.needsUpdate=true
  }
  return {begin(){mesh.count=0},carry,add,end,mesh}
}
