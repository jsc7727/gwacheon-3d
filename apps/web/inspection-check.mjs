import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import * as T from 'three'
import {courtPoints,makeFloor} from './inspection-floor.js'
import {frontageViews,returnViews} from './inspection-views.js'

const {buildings}=JSON.parse(readFileSync(new URL('../../packages/assets/map.json',import.meta.url)))
const rings=buildings.B_12292.architectureReview.courts
assert.equal(rings.length,2)
const floor=new T.Mesh(makeFloor(rings))
floor.rotation.x=-Math.PI/2
floor.position.set(-653.827,6.45,-637.149)
floor.updateMatrixWorld()
const ray=new T.Raycaster()
function hasGround(p){
  ray.set(p.clone().setY(100),new T.Vector3(0,-1,0))
  return ray.intersectObject(floor,false).length>0
}
const centers=rings.map(ring=>{
  const pts=courtPoints([ring],floor.position)
  const center=new T.Box3().setFromPoints(pts).getCenter(new T.Vector3())
  assert.ok(!hasGround(center))
  for(const p of pts)assert.ok(!hasGround(p.lerp(center,.08)))
  return center
})
// The courts are of different lengths. Test the midpoint of the gap
// between the nearest edges along the shared axis, not the two centroids.
const axis=centers[1].clone().sub(centers[0]).normalize()
const near=courtPoints([rings[0]],floor.position).map(p=>p.dot(axis))
const far=courtPoints([rings[1]],floor.position).map(p=>p.dot(axis))
const start=Math.max(...near),end=Math.min(...far)
assert.ok(end-start>3)
for(const t of [.05,.5,.95]){
  const bridge=centers[0].clone().addScaledVector(axis,start+(end-start)*t-centers[0].dot(axis))
  assert.ok(hasGround(bridge))
}
floor.geometry=makeFloor()
for(const p of centers)assert.ok(hasGround(p))
console.log('Web inspection floor has two open courts, an intact bridge and no cutouts on other sites')

// Compare the horizontal bearing, independent of the street camera's pitch.
// The web viewer uses an orthographic lens above the selected building.
let checked=0
for(const batch of ['lanes','gail','north','foothills','avenue','nagil']){
  const url=new URL(`../blender/studies/real/${batch}-review/inspections.json`,import.meta.url)
  for(const {id,renders,result} of JSON.parse(readFileSync(url)).buildings){
    if(result!=='approved'||buildings[id]?.architectureReview?.districtStudy!=='2026-12-frontage')continue
    for(const view of [frontageViews[id],...(returnViews[id]?[returnViews[id]]:[])]){
      assert(view&&view.length===3&&view[2]>0,`Missing inspection direction: ${id}`)
      const xy=new T.Vector2(...view).normalize()
      assert(renders.some(({camera:{eye,target}})=>{
        const direction=new T.Vector2(eye[0]-target[0],eye[1]-target[1]).normalize()
        return xy.dot(direction)>Math.cos(Math.PI/180)
      }),`No reviewed camera within one degree of ${id} ${view}`)
      checked++
    }
  }
}
console.log('Reviewed inspection directions:',checked)

// 6na-gil west · nagil/r2
for(const id of ["B_446","B_12096","B_12734","B_13391","B_14234"]){
  assert.equal(buildings[id]?.architectureReview?.districtStudy,'2026-12-frontage',id)
  assert.ok(frontageViews[id] && returnViews[id],id+' missing approved camera pair')
}
