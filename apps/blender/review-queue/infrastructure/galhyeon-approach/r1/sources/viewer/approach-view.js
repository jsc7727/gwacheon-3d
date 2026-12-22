// Pure scene selection and local camera geometry, shared by both terminals.
import {Vector3} from 'three'

export function chunkStation(id,piers){
  const extension=/^(A[12])_(approach|bank)$/.exec(id)
  const labels=extension?[extension[1]]:id.split('-')
  const ends=labels.map(label=>piers.findIndex(p=>p.label===label))
  if(ends.some(i=>i<0))throw Error('구간에 해당하는 지점이 없습니다 '+id)
  return {ends,extension:extension?.[2]}
}

export function shown({extension,ends},selected,bridgeOnly,banks){
  if(extension){
    return !bridgeOnly && (banks||extension!=='bank') && (selected<0||ends.includes(selected))
  }
  return selected<0 || (ends.length===1?Math.abs(ends[0]-selected)<=1:ends.includes(selected))
}

export function roadCamera(sections,sign,reverse){
  const point=row=>{
    const width=sign>0?row.rightM:row.leftM
    const offset=sign*.47*width
    const z=row.crownZ-.02*Math.max(0,Math.abs(offset)-.95)
    return new Vector3(row.centre[0]+offset*row.across[0],z+1.56,
                       -row.centre[1]-offset*row.across[1])
  }
  const outer=point(sections.at(-1)),inner=point(sections[0])
  return reverse?[inner,outer]:[outer,inner]
}

export function undersideCamera(p,sign,reverse,lowY){
  const side=sign*(reverse?-1:1)
  const eye=p.origin.clone().addScaledVector(p.right,side*39).addScaledVector(p.forward,sign*21)
  const target=p.origin.clone().addScaledVector(p.right,side*12).addScaledVector(p.forward,-sign*3)
  eye.y=lowY+2.38
  target.y=lowY+(p.crownZ-lowY)*.52
  return [eye,target]
}
