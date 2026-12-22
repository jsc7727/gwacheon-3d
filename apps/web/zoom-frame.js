import {Quaternion,Vector3} from 'three'

const shift=new Vector3(),inverse=new Quaternion()
// Reproject colour and depth together when the new orthographic view lies
// wholly inside the previous one. Over 2x, even the supersampled map needs
// a new full-resolution frame. No extrapolation beyond the viewport.
export function zoomFrame(from,to,out){
  if(!from?.isOrthographicCamera||!to.isOrthographicCamera||
    from.left!==to.left||from.right!==to.right||from.top!==to.top||from.bottom!==to.bottom||
    from.near!==to.near||from.far!==to.far||Math.abs(from.quaternion.dot(to.quaternion))<1-1e-12)return false
  const scale=from.zoom/to.zoom
  if(scale<.5||scale>1)return false
  shift.subVectors(to.position,from.position).applyQuaternion(inverse.copy(from.quaternion).invert())
  const u=.5*(1-scale)+shift.x*from.zoom/(from.right-from.left)
  const v=.5*(1-scale)+shift.y*from.zoom/(from.top-from.bottom)
  if(Math.min(u,v)<-1e-6||Math.max(u,v)+scale>1.000001)return false
  out.set(u,v,scale,shift.z/(from.far-from.near))
  return true
}
