import * as T from 'three'

export async function loadActors(ground){
  const {loadRig}=await import('./rig.js')
  return actorFactory(await loadRig(),ground)
}

export function actorFactory(template,ground){
  return function createActor(){
    const group=template.clone(true)
    const joint=name=>group.getObjectByName(name)
    const hips=joint('Hips'),spine=joint('Spine'),head=joint('Head')
    const limbs=['L','R'].map(side=>['Thigh','Shin','Shoe','Upper','Lower'].map(part=>joint(part+side)))
    const feet=limbs.map(([thigh,shin,foot])=>({
      side:thigh.position.x,upper:-shin.position.y,lower:-foot.position.y,
      stride:0,lift:0,floor:0
    }))
    const divisions=6
    const shadow=new T.Mesh(new T.PlaneGeometry(.96,1.16,divisions,divisions),new T.ShaderMaterial({
      transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,
      uniforms:{opacity:{value:.25}},
      vertexShader:`
        varying vec2 point;
        void main(){
          point=2.*uv-1.;
          gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
        }`,
      fragmentShader:`
        varying vec2 point;
        uniform float opacity;
        void main(){
          float falloff=1.-smoothstep(.0,1.,dot(point,point));
          gl_FragColor=vec4(.013,.024,.033,opacity*falloff*falloff);
          #include <colorspace_fragment>
        }`
    }))
    shadow.rotation.x=-Math.PI/2
    group.add(shadow)
    const vertices=shadow.geometry.attributes.position.setUsage(T.DynamicDrawUsage)
    let phase=0,lastX=Infinity,lastY=Infinity,lastHeading=Infinity
    function pose(x,y,z,facing,speed,dt,time,rise=0,recoil=0) {
      const jump=T.MathUtils.smoothstep(rise,0,.83)
      // Keep the soft contact shadow on the pavement, even across a kerb.
      const scale=group.scale.y
      if(Math.hypot(x-lastX,y-lastY)>.025||Math.abs(facing-lastHeading)>.05){
        const c=Math.cos(facing)*scale,s=Math.sin(facing)*scale
        for(let i=0;i<vertices.count;i++){
          const u=vertices.getX(i),v=vertices.getY(i)
          vertices.setZ(i,(ground(x+u*c+v*s,y-u*s+v*c)-z+rise)/scale)
        }
        vertices.needsUpdate=true
        lastX=x;lastY=y;lastHeading=facing
      }
      shadow.position.y=(.017-rise)/scale
      shadow.material.uniforms.opacity.value=.27-jump*.19
      group.position.set(x,z,-y)
      group.rotation.y=-facing
      const weight=T.MathUtils.smoothstep(speed,0,.9),sprint=T.MathUtils.smoothstep(speed,2,4.6)
      const step=.64+.35*sprint
      phase=(phase+speed*dt*Math.PI/(step*scale))%(Math.PI*2)
      const beat=Math.sin(phase)*weight
      // The root follows the physics capsule. Absorb impact at the knees
      // first, then recover with the chest and arms over the next few frames.
      const touchdown=(1-recoil)
      const absorb=(delay)=>T.MathUtils.smoothstep(touchdown,delay,delay+.32)*
        (1-T.MathUtils.smoothstep(touchdown,delay+.32,1))
      const compression=absorb(0),follow=absorb(.17)
      const crouch=(.047+.054*sprint)*weight+.105*jump+.091*compression
      let hipHeight=.952-crouch+(.019-.051*sprint)*Math.cos(2*phase)*weight
      hips.position.x=-.017*Math.cos(phase)*weight*(1-jump)
      hips.rotation.y=.075*beat
      spine.rotation.y=-.17*beat
      spine.rotation.x=-.025-.05*weight-.15*sprint-.095*follow
      spine.rotation.z=.019*weight*Math.cos(phase)*(1-jump)
      head.rotation.x=.04+.04*weight+.09*sprint+.054*follow
      head.rotation.y=.055*beat
      head.rotation.z=-.7*spine.rotation.z
      const contact=1-.31*sprint
      const yaw=hips.rotation.y-facing,cos=Math.cos(yaw),sin=Math.sin(yaw)
      const east=x+hips.position.x*scale*Math.cos(facing),north=y-hips.position.x*scale*Math.sin(facing)
      for(let i=0;i<2;i++){
        const foot=feet[i],u=(phase/Math.PI+i+contact*.5)%2
        // During stance, the ankle travels backwards at the world speed.
        // Match that same velocity at the endpoints of the airborne arc.
        const t=Math.max(0,(u-contact)/(2-contact))
        const swing=(T.MathUtils.smoothstep(t,0,1)-.5)*contact-(2-contact)*t*(1-t)*(1-2*t)
        const travel=(u<contact?contact*.5-u:swing)*step
        const planted=(travel*weight-foot.side*Math.sin(hips.rotation.y))/Math.cos(hips.rotation.y)
        foot.stride=planted*(1-jump)+(i?-.21:.25)*jump
        foot.lift=Math.sin(Math.PI*t)**2*(.117+sprint*.174)*weight*(1-jump)+jump*(i?.078:.22)
        const e=east+scale*(cos*foot.side-sin*foot.stride)
        const n=north+scale*(sin*foot.side+cos*foot.stride)
        // Sample the two shoes separately across kerbs. The centre and
        // collision height are still controlled by the walking simulation.
        foot.floor=.093+(1-jump)*T.MathUtils.clamp((ground(e,n)-z+rise)/scale,-.12,.12)
        const reach=foot.upper+foot.lower-.001
        hipHeight=Math.min(hipHeight,foot.floor+foot.lift+Math.sqrt(reach*reach-foot.stride*foot.stride))
      }
      hips.position.y=hipHeight
      for(let i=0;i<2;i++){
        const [thigh,shin,foot,arm,elbow]=limbs[i]
        const a=phase+i*Math.PI
        const swing=Math.sin(a)*weight
        const {upper,lower,stride,lift,floor}=feet[i]
        const reach=hipHeight-floor-lift
        const d=Math.hypot(stride,reach)
        const bend=Math.acos(T.MathUtils.clamp((d*d-upper*upper-lower*lower)/(2*upper*lower),-1,1))
        thigh.rotation.x=Math.atan2(stride,reach)+Math.atan2(lower*Math.sin(bend),upper+lower*Math.cos(bend))
        shin.rotation.x=-bend
        foot.rotation.x=-thigh.rotation.x-shin.rotation.x-.64*lift
        foot.rotation.y=-hips.rotation.y*(1-jump)
        arm.rotation.x=swing*(.48+.25*sprint)*(1-jump)-.1+jump*(i?.97:-.57)+.088*follow
        arm.rotation.z=(i?1:-1)*(.34*jump+.105*compression)
        elbow.rotation.x=.18+weight*(.16+.65*sprint)-.1*swing
      }
    }
    return {group,pose}
  }
}
