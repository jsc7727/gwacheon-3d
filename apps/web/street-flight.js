import {MathUtils,Quaternion,Vector3} from 'three'

const axis=new Vector3(),forward=new Vector3(),pivot=new Vector3()
const start=new Vector3(),end=new Vector3(),local=new Vector3()
const inverse=new Quaternion()
const smooth=MathUtils.smoothstep
const mix=MathUtils.lerp

// Both cameras are unparented in the city scene. Interpolate the framing
// at the landing point, not the raw lens angle of the distant map camera.
// The function has no timeline state: reversing progress retraces the flight.
export function flightCamera(mapCamera,walkCamera,foot,progress,out,rig){
  const t=MathUtils.clamp(progress,0,1)
  const s=smooth(t,0,1)
  const map=mapCamera,walk=walkCamera
  out.aspect=walk.aspect
  out.fov=walk.fov
  out.zoom=walk.zoom
  out.up.copy(walk.up)
  if(t===0||t===1){
    const src=t===0?map:walk
    out.near=src.near
    out.far=src.far
    out.position.copy(src.position)
    out.quaternion.copy(src.quaternion)
    out.projectionMatrix.copy(src.projectionMatrix)
  }else{
    // Pitch and azimuth separately, so a near-vertical map or a turn across
    // north never introduces roll. The right axes survive a vertical view.
    axis.set(1,0,0).applyQuaternion(map.quaternion)
    const yaw=Math.atan2(-axis.z,axis.x)
    axis.set(1,0,0).applyQuaternion(walk.quaternion)
    const delta=Math.atan2(-axis.z,axis.x)-yaw
    const turn=Math.atan2(Math.sin(delta),Math.cos(delta))
    forward.set(0,0,-1).applyQuaternion(map.quaternion)
    const pitch0=Math.asin(MathUtils.clamp(forward.y,-1,1))
    // Preserve any shift between the clicked point and its safe walking cell.
    const depth=start.copy(foot).sub(map.position).dot(forward)
    start.copy(map.position).addScaledVector(forward,depth)
    forward.set(0,0,-1).applyQuaternion(walk.quaternion)
    const pitch1=Math.asin(MathUtils.clamp(forward.y,-1,1))
    const back=Math.hypot(walk.position.x-foot.x,walk.position.z-foot.z)
    const reach=Math.max(1.4,back/Math.max(.1,Math.cos(pitch1)))
    end.copy(walk.position).addScaledVector(forward,reach)
    pivot.lerpVectors(start,end,s)
    const approach=mix(pitch0,Math.min(pitch1,-.23),smooth(t,.13,.83))
    // Only look up once the lens has descended to street level. Otherwise
    // an upward gaze while zooming out can briefly leave the city behind it.
    const pitch=mix(approach,pitch1,smooth(t,.63,1))
    out.rotation.set(pitch,yaw+smooth(t,.04,.93)*turn,0,'YXZ')

    // In orthographic projection a long retreat along the viewing direction
    // has no scale effect. Take it out above the roofs. The rest of the
    // descent stays directly above the walker's collision-limited camera.
    const retreat=(1-smooth(t,0,.34))**4
    out.position.lerpVectors(walk.position,map.position,retreat)
    const lift=145*(1-smooth(t,.25,.89))**3
    out.position.y+=(1-retreat)*lift
    // The off-axis projection below keeps the same subject placement even
    // when the physical descent needs to pass beside an overhang.
    rig?.flight(walk,foot,out.position,lift,retreat)
    out.near=mix(walk.near,map.near,retreat)
    out.far=mix(walk.far,map.far,retreat)

    // In view space let d=-z. The homogeneous divisor 1+k*(d-focus)
    // is 1 on the chosen framing plane. It goes from orthographic (k=0)
    // to pinhole (k=1/focus). Solve z_clip so near/far still map to -1/+1.
    local.copy(pivot).sub(out.position).applyQuaternion(inverse.copy(out.quaternion).invert())
    const focus=Math.max(out.near+.01,-local.z)
    const half=(map.top-map.bottom)/map.zoom/2
    const halfWidth=(map.right-map.left)/map.zoom/2
    const aperture=Math.tan(MathUtils.degToRad(walk.fov)*.5)/walk.zoom
    const height=half*(reach*aperture/half)**s
    const k=s/(s*focus+(1-s)*height/aperture)
    const w0=1-k*focus
    const n=out.near,f=out.far
    const a=(2*w0+k*(f+n))/(f-n),b=-(w0*(f+n)+2*k*n*f)/(f-n)
    const sy=1/height,sx=1/(halfWidth*(reach*aperture*walk.aspect/halfWidth)**s)
    out.projectionMatrix.set(
      sx,0,0,-sx*local.x,
      0,sy,0,-sy*local.y,
      0,0,-a,b,
      0,0,-k,w0).multiplyScalar(mix(1,reach,s))
  }
  out.projectionMatrixInverse.copy(out.projectionMatrix).invert()
  out.updateMatrixWorld()
  return out
}
