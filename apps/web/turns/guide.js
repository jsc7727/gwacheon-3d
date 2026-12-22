import * as T from 'three'
import data from './paths.json' with {type:'json'}
import {returnPaths} from '../citizens/return-paths.js'

// These are temporary route markings for the selected replay. No road or
// pedestrian geometry is written back to the map or navigation grid.
const tracks=new Map(data.paths.filter(p=>!p.reviewOnly).map(p=>[p.id,p.points]))
tracks.set('J07',returnPaths['J07E-J07W'])
tracks.set('J09',returnPaths['J09W-J09E'])
export function guidePoints(id){return tracks.get(id)}
// Short transverse marks on the estimated J09 span help distinguish it
// from an ordinary road crossing. Only the replay draws this annotation.
// The registered paving reaches 2.57 m and 2.20 m in from the two ends.
// Mark spacing and width are for legibility, not road inventory values.
function estimatedCrossing(path){
  const verts=[],dir=path.at(-1).clone().sub(path[0]).setY(0).normalize()
  const across=new T.Vector3(dir.z,0,-dir.x).multiplyScalar(2.2)
  const d=path.map(p=>p.clone().sub(path[0]).dot(dir))
  function at(s){
    const i=d.findIndex(v=>v>=s)
    const point=path[i-1].clone().lerp(path[i],(s-d[i-1])/(d[i]-d[i-1]))
    point.y-=.032
    return point
  }
  for(let s=2.85;s+.54<d.at(-1)-2.45;s+=1.08){
    const a=at(s),b=at(s+.54)
    const l=a.clone().sub(across),r=a.add(across),u=b.clone().sub(across),v=b.add(across)
    verts.push(l,r,u,u,r,v)
  }
  const marks=new T.Mesh(new T.BufferGeometry().setFromPoints(verts),
    new T.MeshBasicMaterial({color:0xe6eef5,transparent:true,opacity:.68,depthWrite:false,
      side:T.DoubleSide,toneMapped:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}))
  marks.name='EstimatedJ09'
  return marks
}
function ribbon(points,id){
  const walk=id==='J07'||id==='J09'
  const path=points.map(([x,n,z])=>new T.Vector3(x,z+(walk?.072:.062),-n))
  const width=walk?.16:.43
  const verts=[],arrows=[]
  const at=(i)=>path[Math.min(path.length-1,Math.max(0,i))]
  let left,right,last=walk?2:4,d=0
  const gap=walk?2.6:7.5
  for(let i=0;i<path.length;i++){
    const p=path[i],f=at(i+1).clone().sub(at(i-1)).normalize()
    const side=new T.Vector3(f.z,0,-f.x).normalize()
    const a=p.clone().addScaledVector(side,-width),b=p.clone().addScaledVector(side,width)
    if(i){
      const prev=at(i-1)
      const len=p.distanceTo(prev)
      verts.push(left,right,a,a,right,b)
      while(last<d+len){
        const center=prev.clone().lerp(p,(last-d)/len)
        center.y+=.018
        const vertex=(x,z)=>center.clone().addScaledVector(side,x*width).addScaledVector(f,z*width)
        const tip=vertex(0,2),back=vertex(0,.28)
        for(const sign of [-1,1]){
          const outer=vertex(sign*2,-.18),inner=vertex(sign*2,-1.9)
          arrows.push(tip,outer,inner,tip,inner,back)
        }
        last+=gap
      }
      d+=len
    }
    left=a;right=b
  }
  const group=new T.Group()
  if(id==='J09')group.add(estimatedCrossing(path))
  for(const [pts,color,opacity] of [[verts,0x1678e8,.84],[arrows,0xffffff,1]]){
    const geo=new T.BufferGeometry().setFromPoints(pts)
    const mat=new T.MeshBasicMaterial({color,depthWrite:false,transparent:true,opacity,
      side:T.DoubleSide,toneMapped:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2})
    const part=new T.Mesh(geo,mat)
    part.renderOrder=opacity===1?2:1
    group.add(part)
  }
  return group
}
export function routeGuide(scene){
  const built=new Map()
  let selected
  return key=>{
    if(selected?.name!==key){
      if(selected)selected.visible=false
      selected=built.get(key)
      if(!selected&&tracks.has(key)){
        selected=ribbon(tracks.get(key),key)
        selected.name=key
        built.set(key,selected)
        scene.add(selected)
      }
      if(selected)selected.visible=true
    }
    return !!selected
  }
}
