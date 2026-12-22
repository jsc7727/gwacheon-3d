import * as T from 'three'

// Whitish undershirt, inner sleeve, trousers. Keep the hidden surfaces
// close in colour to the corresponding opening in the outer layer.
const palette={
  E:['Denim',0xe1dbd1,0x657c9e,0x423e43],
  F:['Cardigan',0xebe5dc,0xe5b45d,0x809bb9],
  G:['Rugby',0x354c42,0x32473e,0xb49a79]
}

// Horizontal sections in Walker joint space, from bottom to top.
// Each row holds height, two radii, centre Z and lateral offset. Only the
// centre is mirrored, so winding and normals stay outward on both sides.
function shell(rows,side,colour){
  const xyz=[],rgb=[],indices=[],count=16
  const tint=new T.Color(colour)
  for(const [y,w,d,z=0,lateral=0] of rows){
    const base=xyz.length/3
    for(let i=0;i<count;i++){
      const angle=i*Math.PI*2/count
      xyz.push(side*lateral+w*Math.cos(angle),y,z+d*Math.sin(angle))
      rgb.push(tint.r,tint.g,tint.b)
      if(base){
        const a=base+i,b=base+(i+1)%count
        indices.push(a-count,a,b-count,b-count,a,b)
      }
    }
  }
  for(const end of [false,true]){
    const base=end?(rows.length-1)*count:0
    const [y,,,z=0,lateral=0]=end?rows.at(-1):rows[0]
    const centre=xyz.length/3
    xyz.push(side*lateral,y,z)
    rgb.push(tint.r,tint.g,tint.b)
    for(let i=0;i<count;i++){
      const a=base+i,b=base+(i+1)%count
      if(end)indices.push(centre,b,a)
      else indices.push(centre,a,b)
    }
  }
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
  g.setAttribute('color',new T.Float32BufferAttribute(rgb,3))
  g.setIndex(indices)
  g.computeVertexNormals()
  return g
}

// Call on the player's clone only. The source Walker meshes are not used
// as collision geometry and the shared citizens' clothing stays untouched.
export function createBody(group,style){
  if(!Object.hasOwn(palette,style))throw RangeError('Unknown Walker style '+style)
  const [label,shirt,sleeve,pants]=palette[style]
  const material=new T.MeshStandardMaterial({roughness:.94,vertexColors:true})
  const capsules=[],meshes=[],bindings=[]
  const slim=style==='F'
  function part(name,side,colour,rows){
    const joint=group.getObjectByName(name)
    if(!joint)throw Error('Missing Walker joint '+name)
    const mesh=new T.Mesh(shell(rows,side,colour),material)
    mesh.name=label+'_Body_'+name
    mesh.userData.wear='body'
    mesh.userData.part=name
    mesh.castShadow=mesh.receiveShadow=true
    joint.add(mesh)
    meshes.push(mesh)
    const spans=[]
    bindings.push({joint,spans})
    return (radius,[ax,ay,az],[bx,by,bz])=>{
      const localA=new T.Vector3(side*ax,ay,az),localB=new T.Vector3(side*bx,by,bz)
      const a=localA.clone(),b=localB.clone()
      capsules.push({a,b,radius,part:name})
      spans.push({localA,localB,a,b})
    }
  }

  const hips=part('Hips',1,pants,[
    [-.064,.058,.049,.006],[-.051,.101,.064,.008],[-.025,.127,.077,.009],
    [.013,.136,.079,.005],[.047,.129,.075,.004],[.075,.117,.067],
    [slim?.13:.092,.098,.057]
  ])
  hips(.070,[-.054,.013,.005],[.054,.013,.005])
  const torso=part('Spine',1,shirt,[
    [.004,.100,.061],[.042,.115,.072],[.112,.113,.075],
    [.171,.114,.079,-.003],[.230,.122,.087,-.005],
    [.296,slim?.141:.149,.094,-.009],[.337,slim?.141:.153,.092,-.008],
    [.377,slim?.137:.155,.081,-.004],[.404,.128,.067,-.003],
    [.423,.089,.056,-.004],[.436,.046,.039,-.006]
  ])
  torso(.070,[-.036,.077,0],[.036,.077,0])
  torso(.077,[-.035,.19,-.003],[.035,.19,-.003])
  torso(.083,[-.05,.299,-.008],[.05,.299,-.008])
  torso(.052,[-.081,.368,-.004],[.081,.368,-.004])

  for(const [tag,s] of [['L',-1],['R',1]]){
    const arm=part('Upper'+tag,s,sleeve,[
      [-.322,.022,.026,.003,.048],[-.303,.039,.044,.003,.048],
      [-.254,.046,.050,.003,.043],[-.177,.048,.056,.002,.033],
      [-.107,.051,.058,.002,.023],[-.059,.052,.061,.002,.013],
      [-.022,.049,.059,.002,.003],
      // The rugby shirt slopes farther in at the shoulder seam.
      style==='G'?[.001,.028,.036,.001,-.024]:[.005,.036,.042,.001,-.012],
      style==='G'?[.011,.015,.019,0,-.032]:[.013,.021,.028,0,-.022]
    ])
    arm(.041,[.006,-.034,.002],[.046,-.283,.003])

    // The denim sleeve is rolled up. Its exposed forearm and the palms
    // of all three outfits already have a separate sculpted skin surface.
    const elbow=part('Lower'+tag,s,style==='E'?0xf3bc94:sleeve,[
      [-.225,.018,.021,-.014],[-.204,.024,.027,-.014,.002],
      [-.156,.029,.035,-.012,.004],[-.111,.036,.041,-.010,.005],
      [-.063,.042,.046,-.006,.005],[-.016,.041,.044,.001,.002],
      [.007,.036,.038,.003],[.022,.021,.023,.003]
    ])
    elbow(.035,[.003,-.013,0],[.005,-.095,-.009])
    elbow(.023,[.005,-.096,-.009],[0,-.208,-.014])

    const thigh=part('Thigh'+tag,s,pants,[
      [-.451,.025,.031,-.005],[-.428,.048,.053,-.006],
      [-.376,.055,.061,-.009,.003],[-.302,.058,.064,-.006,.004],
      [-.230,.061,.068,0,.003],[-.149,.067,.076,.004,.002],
      [-.082,.067,.078,.005],[-.032,.062,.073,.004,-.003],
      [.007,.051,.059,.004,-.005],[.022,.035,.041,.002,-.007]
    ])
    thigh(.061,[-.003,-.050,.004],[.002,-.184,.002])
    thigh(.051,[.003,-.186,.002],[.003,-.402,-.006])

    // G ends above the ankle. Taper into the existing visible calf.
    const shin=part('Shin'+tag,s,style==='G'?0xf3bc94:pants,[
      [-.396,.018,.021],[-.363,.025,.030],[-.305,.029,.035,.002],
      [-.242,.035,.044,.006,.002],[-.172,.046,.053,.011,.003],
      [-.114,.052,.059,.012,.004],[-.064,.049,.052,.006,.003],
      [-.013,.045,.047,-.003],[.016,.035,.037,-.005],[.023,.022,.027,-.006]
    ])
    shin(.043,[.002,-.022,-.002],[.003,-.165,.009])
    shin(.026,[.002,-.167,.009],[0,-.372,0])
  }

  // The caller updates matrixWorld after posing the rig. Undo the entire
  // root transform, including the cardigan's scale and any scene parent.
  // Keep capsule arrays and vectors stable for the cloth solver.
  const inverse=new T.Matrix4(),local=new T.Matrix4()
  function update(){
    inverse.copy(group.matrixWorld).invert()
    for(const {joint,spans} of bindings){
      local.multiplyMatrices(inverse,joint.matrixWorld)
      for(const span of spans){
        span.a.copy(span.localA).applyMatrix4(local)
        span.b.copy(span.localB).applyMatrix4(local)
      }
    }
    return capsules
  }
  update()
  return {update,capsules,meshes}
}
