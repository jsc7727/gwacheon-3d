import {Vector3} from 'three'
import {depthTest} from '../bus-picking.js'

// Only consider the head-to-foot segment of visible citizens. At district
// scale ignore scattered subpixel silhouettes so buildings stay selectable.
export function residentPicker(renderer,depth){
  const a=new Vector3(),b=new Vector3()
  let check
  return function pick(list,camera,x,y,canvas,verify=true,occluded=null){
    if(!list||!camera||!canvas)return null
    const {left,top,width:w,height:h}=canvas.getBoundingClientRect()
    if(!w||!h||x<left||y<top||x>left+w||y>top+h)return null
    if(camera.isOrthographicCamera&&(camera.right-camera.left)/camera.zoom>470)return null
    const u=x-left,v=y-top,touch=globalThis.matchMedia?.('(pointer:coarse)').matches
    const candidates=[]
    for(const person of list.values()){
      if(!person.onScreen||person.fade<.35)continue
      const scale=person.look.scale
      a.set(person.x,person.y+.16*scale,person.z).project(camera)
      b.set(person.x,person.y+(person.activity==='sitBench'?1.23:1.72)*scale,person.z).project(camera)
      if(b.z<=-1||b.z>=1)continue
      const dx=(b.x-a.x)*w*.5,dy=-(b.y-a.y)*h*.5
      const ru=u-(1+a.x)*w*.5,rv=v-(1-a.y)*h*.5
      const len=dx*dx+dy*dy
      const f=Math.max(0,Math.min(1,(ru*dx+rv*dy)/Math.max(.001,len)))
      const err=Math.hypot(ru-dx*f,rv-dy*f)
      const tolerance=(touch?12:5)+Math.min(48,.19*Math.sqrt(len))
      if(err>tolerance)continue
      candidates.push({person,err,z:b.z,point:a.clone().lerp(b,f)})
    }
    candidates.sort((a,b)=>a.err-b.err||a.z-b.z)
    for(const c of candidates){
      if(verify&&camera.isOrthographicCamera){
        check??=depthTest(renderer,depth)
        if(!check(c.point))continue
      }else if(verify&&occluded?.(camera,c.person))continue
      return c.person
    }
    return null
  }
}
