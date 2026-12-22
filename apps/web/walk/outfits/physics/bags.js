import * as T from 'three'

const {clamp,smoothstep}=T.MathUtils
const down=new T.Vector3(0,-1,0)
const torsoOrLeg=/^(?:Hips|Spine|Thigh[LR]|Shin[LR])$/
const unit=t=>clamp(t,0,1)

// Closest separation between two finite axes, including parallel segments
// and zero-length body capsules. The pack sections always have nonzero length.
function separation(pack,body,delta,u,v){
  u.subVectors(pack.b,pack.a)
  v.subVectors(body.b,body.a)
  delta.subVectors(pack.a,body.a)
  const aa=u.lengthSq(),ab=u.dot(v),bb=v.lengthSq()
  const ad=u.dot(delta),bd=v.dot(delta),det=aa*bb-ab*ab
  let s=det>1e-12?unit((ab*bd-bb*ad)/det):0
  const t=bb>1e-12?unit((ab*s+bd)/bb):0
  s=unit((ab*t-ad)/aa)
  return delta.addScaledVector(u,s).addScaledVector(v,-t).length()
}

// The straps, piping and clasps are separate material batches on Spine.
// Use their rest positions to give coincident stitches the same weight.
// Above the grip the lilac handle stays entirely in the hand's frame.
function bindStrap(mesh,tote){
  const geometry=mesh.geometry=mesh.geometry.clone()
  const {position,normal}=geometry.attributes
  const rest=position.array.slice(),restN=normal.array.slice(),moving=[]
  for(let i=0;i<rest.length;i+=3){
    const y=rest[i+1],z=rest[i+2]
    const w=tote?1-smoothstep(y,.105,.304):
      (1-smoothstep(y,.139,.342))*smoothstep(z,-.127,.093)
    if(w>0)moving.push({i,w})
  }
  if(!moving.length)return null
  position.setUsage(T.DynamicDrawUsage)
  normal.setUsage(T.DynamicDrawUsage)
  geometry.computeBoundingSphere()
  geometry.boundingSphere.radius+=.225
  const p=new T.Vector3(),q=new T.Vector3()
  return (rotation,translation)=>{
    if(!rotation){
      position.array.set(rest)
      normal.array.set(restN)
    }else for(const {i,w} of moving){
      p.fromArray(rest,i)
      q.copy(p).applyQuaternion(rotation).add(translation)
      p.lerp(q,w).toArray(position.array,i)
      p.fromArray(restN,i)
      q.copy(p).applyQuaternion(rotation)
      p.lerp(q,w).normalize().toArray(normal.array,i)
    }
    position.needsUpdate=normal.needsUpdate=true
  }
}

// Axes follow the actual section cuts in denim.js and cardigan.js. Clothing
// sees the moving outer shell, not a large sphere filling the entire tote.
function sections(tote){
  if(tote)return [
    [[.226,.048,-.05],[.226,.048,.085],.062],
    [[.247,-.054,-.026],[.247,-.054,.093],.074],
    [[.267,-.151,-.014],[.267,-.151,.105],.077]
  ]
  const rotation=new T.Quaternion().setFromEuler(new T.Euler(0,.50,-.13,'YXZ'))
  const centre=new T.Vector3(.115,.053,.152)
  const point=(x,y)=>new T.Vector3(x,y,.005).applyQuaternion(rotation).add(centre).toArray()
  return [-.054,0,.052].map(y=>[point(-.08,y),point(.08,y),.054])
}

export function createBags(group,style){
  const pieces=[],straps=[],capsules=[]
  const tote=style==='F'
  const spine=group.getObjectByName('Spine')
  for(const mesh of spine?.children??[]){
    if(!mesh.isMesh)continue
    if(mesh.userData.wear==='bag')pieces.push(mesh)
    if(mesh.userData.wear==='strap')straps.push(mesh)
  }
  if(!pieces.length)return {step(){},reset(){},capsules}
  const deform=straps.map(m=>bindStrap(m,tote)).filter(Boolean)
  const spans=sections(tote).map(([a,b,radius])=>{
    const part={a:new T.Vector3(),b:new T.Vector3(),radius,part:'bag'}
    capsules.push(part)
    return {a:new T.Vector3(...a),b:new T.Vector3(...b),part}
  })
  // Effective suspension lengths reflect a tight crossbody strap versus a
  // loose shoulder tote. Only the two free swing axes are integrated.
  // Seat the inner face on the loose garment rather than the undershirt.
  // The rear pack lies flatter across the back. The tote hangs below the cuff.
  const bind=tote?new T.Vector3(.248,-.055,.035):new T.Vector3(.115,.053,.152)
  const centre=tote?new T.Vector3(.315,-.091,.043):new T.Vector3(.054,.066,.233)
  const fit=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),tote?0:-.245)
  const restShift=centre.clone().sub(bind.clone().applyQuaternion(fit))
  const length=tote?.312:.23,limit=tote?.217:.155
  const stiffness=tote?30:71,drag=tote?4.8:7.5
  const pivot=centre.clone()
  pivot.y+=length
  const frame=new T.Matrix4(),inverse=new T.Matrix4()
  const rest=new T.Vector3(),previousRest=new T.Vector3(),bob=new T.Vector3()
  const velocity=new T.Vector3(),relative=new T.Vector3(),candidate=new T.Vector3()
  const direction=new T.Vector3(),rotation=new T.Quaternion(),translation=new T.Vector3()
  const swing=new T.Quaternion()
  const delta=new T.Vector3(),u=new T.Vector3(),v=new T.Vector3()
  const localShift=new T.Vector3(),shift=new T.Vector3(),out=new T.Vector3()
  function pose(){
    frame.copy(group.matrixWorld).invert().multiply(spine.matrixWorld)
    inverse.copy(frame).invert()
    rest.copy(centre).applyMatrix4(frame)
  }
  function locate(){
    for(const {a,b,part} of spans){
      part.a.copy(a).applyQuaternion(rotation).add(translation).applyMatrix4(frame)
      part.b.copy(b).applyQuaternion(rotation).add(translation).applyMatrix4(frame)
    }
  }
  const elbow=new T.Vector3(),left=new T.Vector3(),right=new T.Vector3()
  function seat(){
    // Inflate the elliptical hem by the radius of each pack section,
    // tapering the clearance above the waist as in the jacket pattern.
    let lift=0
    for(const {a,b,part} of spans){
      left.copy(a).applyQuaternion(rotation).add(translation)
      right.copy(b).applyQuaternion(rotation).add(translation)
      for(let i=0;i<=4;i++){
        delta.lerpVectors(left,right,i*.25)
        const waist=smoothstep(delta.y,.012,.128)
        const rx=(tote?.23:.218)-waist*.028+part.radius
        const rz=(tote?.18:.182)-waist*.04+part.radius
        const n=tote?(delta.z-.005)/rz:delta.x/rx
        const surface=Math.sqrt(Math.max(0,1-n*n))*(tote?rx:rz)
        lift=Math.max(lift,surface-(tote?delta.x:delta.z-.005))
      }
    }
    if(tote)translation.x+=lift
    else translation.z+=lift
  }
  function project(body){
    // Translate the entire pack at contact. The end pieces of the webbing
    // share this correction. The bent cardigan elbow meets the top of the
    // tote from above. The swinging denim cuff pushes across the back.
    shift.set(0,0,0)
    out.set(tote?1:.48,0,tote?0:.88).transformDirection(frame)
    elbow.set(tote?0:-1,tote?-1:0,0).transformDirection(frame)
    for(let pass=0;pass<3;pass++){
      let changed=false
      for(const other of body){
        const sleeve=other.part==='UpperR'||other.part==='LowerR'
        if(!sleeve&&!torsoOrLeg.test(other.part))continue
        for(const part of capsules){
          const distance=separation(part,other,delta,u,v)
          const depth=part.radius+(sleeve?(tote?.064:.096):other.radius)+.004-distance
          if(depth<=1e-6)continue
          if(sleeve)delta.copy(elbow)
          else if(distance<1e-7||delta.dot(out)<=0)delta.copy(out)
          else delta.multiplyScalar(1/distance)
          const push=Math.min(depth,.073-shift.length())
          if(push<=0)break
          delta.multiplyScalar(push)
          shift.add(delta)
          for(const piece of capsules){piece.a.add(delta);piece.b.add(delta)}
          changed=true
        }
      }
      if(!changed)break
    }
    if(shift.lengthSq()>0){
      localShift.copy(shift).transformDirection(inverse).multiplyScalar(shift.length())
      translation.add(localShift)
    }
  }
  // The existing rest envelope supports the bag at rest. Also let the
  // moving cloth push the pack before the next fabric projection. Reuse
  // the previous solved panel in the same local frame, with compliant
  // release so the load does not snap back when a crease slides past it.
  const press=new T.Vector3()
  let pressure=0
  function clothContact(panels,dt){
    if(!panels)return
    let depth=0
    for(const {a,b,radius} of capsules){
      u.subVectors(b,a)
      const inv=1/Math.max(1e-9,u.lengthSq())
      for(const {positions,material} of panels){
        const r=radius+material.thickness+.004
        for(let i=0;i<positions.length;i+=3){
          delta.fromArray(positions,i).sub(a)
          delta.addScaledVector(u,-unit(delta.dot(u)*inv))
          const d2=delta.lengthSq()
          if(d2<r*r&&delta.dot(out)<0)depth=Math.max(depth,r-Math.sqrt(d2))
        }
      }
    }
    pressure=clamp(depth,Math.max(0,pressure-.10*dt),Math.min(.018,pressure+.29*dt))
    if(!pressure)return
    press.copy(out).multiplyScalar(pressure)
    for(const p of capsules){p.a.add(press);p.b.add(press)}
    translation.add(press.transformDirection(inverse).multiplyScalar(pressure))
  }
  function apply(reset){
    for(const mesh of pieces){
      mesh.quaternion.copy(rotation)
      mesh.position.copy(translation)
      mesh.updateMatrixWorld(true)
    }
    for(const bend of deform)bend(reset?null:rotation,translation)
  }
  function reset(){
    pose()
    previousRest.copy(rest)
    bob.copy(rest)
    velocity.set(0,0,0)
    rotation.identity()
    swing.identity()
    pressure=0
    translation.set(0,0,0)
    locate()
    apply(true)
  }
  function step(dt,acceleration,body=[],panels){
    if(!(dt>0)||dt>.12){reset();return}
    pose()
    // Root motion is already in the supplied acceleration. Tracking the
    // bob in root space adds the independent bobbing and twist of Spine.
    relative.subVectors(rest,previousRest).multiplyScalar(1/dt)
    velocity.sub(relative).multiplyScalar(Math.exp(-drag*dt)).add(relative)
    velocity.addScaledVector(delta.subVectors(rest,bob),stiffness*dt)
    velocity.addScaledVector(acceleration,dt)
    candidate.copy(bob).addScaledVector(velocity,dt)
    direction.copy(candidate).applyMatrix4(inverse).sub(pivot)
    direction.y=Math.min(-.5*length,direction.y)
    direction.normalize()
    rotation.setFromUnitVectors(down,direction)
    const angle=2*Math.acos(Math.min(1,rotation.w))
    if(angle>limit)rotation.slerp(identity,1-limit/angle)
    // The Walker changes from a pitched running stance to standing in one
    // pose. Limit the relative angular speed before projecting contacts.
    swing.rotateTowards(rotation,1.42*dt/length)
    rotation.copy(swing)
    translation.copy(pivot).add(delta.subVectors(restShift,pivot).applyQuaternion(rotation))
    rotation.multiply(fit)
    seat()
    locate()
    project(body)
    clothContact(panels,dt)
    candidate.copy(bind).applyQuaternion(rotation).add(translation).applyMatrix4(frame)
    velocity.subVectors(candidate,bob).multiplyScalar(1/dt).clampLength(0,2.6)
    bob.copy(candidate)
    previousRest.copy(rest)
    apply(false)
  }
  reset()
  return {step,reset,capsules,get pressure(){return pressure}}
}

const identity=new T.Quaternion()
