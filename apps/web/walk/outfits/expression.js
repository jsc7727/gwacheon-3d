import {DynamicDrawUsage,MathUtils,Matrix4,Quaternion,Vector3} from 'three'

const {smoothstep,clamp}=MathUtils
const tau=2*Math.PI

// Each sculpted strip, ribbon or lock occupies a contiguous indexed region.
// Read region boundaries once. Keep the original face/hair buffers immutable
// for the shared crowd and for other players wearing the same style.
function sections(geometry){
  const ix=geometry.index.array,parts=[]
  let last
  for(let i=0;i<ix.length;i+=3){
    const lo=Math.min(ix[i],ix[i+1],ix[i+2]),hi=Math.max(ix[i],ix[i+1],ix[i+2])
    if(!last||lo>=last.end){last={start:lo,end:hi+1};parts.push(last)}
    else last.end=Math.max(last.end,hi+1)
  }
  return parts
}

function own(mesh){
  const source=mesh.geometry,rest=source.attributes.position.array
  const g=mesh.geometry=source.clone()
  g.computeBoundingSphere()
  g.boundingSphere.radius+=.04
  const position=g.attributes.position.setUsage(DynamicDrawUsage)
  return {position,rest,parts:sections(g)}
}

// Retain the curvature of the original eye socket while narrowing the
// aperture. The local tangent changes sign at the centre of the face.
function eyes(head,style){
  const skin=own(head.getObjectByName('Face_Skin'))
  const eyes=own(head.getObjectByName('Face_Eyes'))
  const lights=own(head.getObjectByName('Face_Catchlights'))
  const ring=eyes.parts[0]
  const cx=Math.abs(eyes.rest[ring.start*3]),cy=eyes.rest[ring.start*3+1]
  let rx=0
  for(let i=ring.start;i<ring.end;i++)rx=Math.max(rx,Math.abs(eyes.rest[i*3]+cx))
  // Select only the separate lash and eyelid strips on the skin batch.
  // Nose, cheek, brow, ear and lip vertices never follow a blink.
  const rims=skin.parts.filter(({start})=>{
    const i=start*3,x=Math.abs(skin.rest[i])
    return Math.abs(x-cx)<rx+.009&&Math.abs(skin.rest[i+1]-cy)<.025&&skin.rest[i+2]<-.09
  })
  const pupils=eyes.parts.filter((_,i)=>i%2===1)
  const tilt=style==='F'?.0025:.001
  const lidWidths=new Float32Array(skin.position.count)
  for(const {start,end} of rims){
    // The upper lash is a tapered five-column strip. Preserve its
    // thickness when the aperture closes and the iris disappears.
    if(head.getObjectByName('Face_Skin').geometry.attributes.color.getX(start)>.15)continue
    for(let i=start;i<end;i++){
      const u=Math.abs((Math.abs(skin.rest[3*i])-cx)/rx)
      lidWidths[i]=((i-start)%5-2)*.0013*(1-.73*Math.min(1,u*u))
    }
  }
  function move({position,rest},parts,blink,dx,dy){
    const a=position.array
    for(const part of parts){
      for(let i=part.start*3;i<part.end*3;i+=3){
        const x=rest[i],y=rest[i+1],u=(Math.abs(x)-cx)/rx
        const lash=position===skin.position?lidWidths[i/3]:0
        const line=cy+tilt*u-.005*Math.max(0,1-u*u)+lash
        const h=(line-y)*blink+dy*(1-blink)
        a[i]=x+dx
        a[i+1]=y+h
        a[i+2]=rest[i+2]+dx*(x/.134)+h*(y-cy+.5*h)/.142-(lash?blink*.0016:0)
      }
    }
    position.needsUpdate=true
  }
  let previous=0,gaze=0,lookUp=0
  return (blink,x,y)=>{
    if(previous===0&&!blink&&Math.abs(x-gaze)<.000025&&Math.abs(y-lookUp)<.000035)return
    const dx=x*(1-blink)
    if(previous||blink){
      move(skin,rims,blink,0,0)
      move(eyes,eyes.parts,blink,0,0)
    }
    move(eyes,pupils,blink,dx,y)
    move(lights,lights.parts,blink,dx,y)
    previous=blink
    gaze=x
    lookUp=y
  }
}

// Damped spring responding to the acceleration of the head in metres.
// Advance in small substeps even when the display drops a frame. The
// scalp, the cap and the first section of each lock stay rigidly attached.
function hairSpring(group,head,locks,style){
  const {position,rest,parts}=own(locks.getObjectByName('Hair-'+style))
  const weights=new Float32Array(position.count),indices=[]
  const long=style==='F',cap=style==='G'
  for(const {start,end} of parts.slice(1)){
    for(let i=start;i<end;i++){
      const y=rest[i*3+1],z=rest[i*3+2]
      const free=smoothstep((i-start)/(end-start),.22,.97)
      const tip=1-smoothstep(y,long?-.088:0,long?.144:.16)
      const fringe=z<-.07&&!cap?.45*(1-smoothstep(y,.16,.235)):0
      const weight=free*Math.max(tip,fringe)
      if(weight>.0001){weights[i]=weight;indices.push(i)}
    }
  }
  const frame=new Matrix4(),rotation=new Matrix4(),inv=new Quaternion(),offset=new Vector3(),speed=new Vector3()
  const anchor=new Vector3(),last=new Vector3(),lastVelocity=new Vector3()
  const acceleration=new Vector3(),velocity=new Vector3()
  const stiffness=long?146:460,damping=long?11:22,limit=long?.036:cap?.0065:.012
  let started=false,asleep=true
  const spine=head.parent,hips=spine.parent
  return (dt,reset)=>{
    // Exclude external preview transforms while retaining true world motion.
    for(const joint of [group,hips,spine,head])joint.updateMatrix()
    frame.copy(group.matrix).multiply(hips.matrix).multiply(spine.matrix).multiply(head.matrix)
    anchor.set(0,.065,.09).applyMatrix4(frame)
    if(!started||reset||dt>.15||anchor.distanceToSquared(last)>.81){
      started=true
      offset.set(0,0,0);speed.set(0,0,0);lastVelocity.set(0,0,0)
    }else if(dt>0){
      velocity.subVectors(anchor,last).multiplyScalar(1/dt)
      acceleration.subVectors(lastVelocity,velocity).multiplyScalar(1/dt).clampLength(0,30)
      lastVelocity.copy(velocity)
      // A vertical impulse mostly compresses the curled ends, and only
      // slightly changes the length of the lock.
      acceleration.y*=.29
      const count=Math.ceil(dt*120),h=dt/count
      for(let i=0;i<count;i++){
        speed.addScaledVector(acceleration,h).addScaledVector(offset,-stiffness*h)
        speed.multiplyScalar(Math.exp(-damping*h))
        offset.addScaledVector(speed,h).clampLength(0,limit)
      }
    }
    last.copy(anchor)
    const still=offset.lengthSq()<1e-11
    if(still&&asleep)return
    asleep=still
    const local=velocity.copy(offset).applyQuaternion(inv.setFromRotationMatrix(rotation.extractRotation(frame)).invert())
    local.multiplyScalar(1/(group.scale.y*locks.scale.y))
    const a=position.array
    for(const i of indices){
      const k=i*3,w=still?0:weights[i]
      a[k]=rest[k]+local.x*w
      a[k+1]=rest[k+1]+local.y*w
      a[k+2]=rest[k+2]+local.z*w
    }
    position.needsUpdate=true
  }
}

export function expression(group,head,locks,style){
  const look=eyes(head,style),swing=hairSpring(group,head,locks,style)
  const delay={E:0,F:1.41,G:2.55}[style]
  const reduced=globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  let previous
  return (speed,dt,time)=>{
    const reset=previous===undefined||time<previous||time-previous>.2
    previous=time
    const t=time+delay
    // Catch the glance before the head turns. The second glance is shorter
    // and the three styles are deliberately out of phase.
    const pulse=(t,span,rise,fall)=>smoothstep(t,0,rise)*(1-smoothstep(t,span-fall,span))
    const idle=1-smoothstep(speed,.2,3)
    const cycle=t%9.5
    const blink=Math.max(pulse(cycle-1.74,.197,.069,.109),pulse(cycle-5.29,.218,.073,.132),
      pulse(cycle-8.14,.18,.061,.108))
    const glance=s=>pulse(cycle-2.04-s,1.43,.11+s,.24)-.8*pulse(cycle-6.14-s,1.04,.12+s,.21)
    const turn=glance(.13)*(.065+.115*idle)
    head.rotation.y-=reduced?0:turn
    head.rotation.x+=reduced?0:.024*idle*Math.sin(tau*t/6.5)
    look(blink,reduced?0:glance(0)*.0047,reduced?0:.00043*Math.sin(t*1.36))
    if(!reduced)swing(dt,reset)
  }
}
