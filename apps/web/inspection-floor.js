import * as T from 'three'

// Both the view bounds and the floor cutouts use local Blender XY coordinates.
// The -90° rotation about X in the scene maps north to -Z.
export function makeFloor(rings){
  if(!rings?.length)return new T.PlaneGeometry(8000,8000)
  const shape=new T.Shape([[-4000,-4000],[-4000,4000],[4000,4000],[4000,-4000]].map(p=>new T.Vector2(...p)))
  shape.holes=rings.map(loop=>new T.Path(loop.map(p=>new T.Vector2(...p))))
  return new T.ShapeGeometry(shape)
}

export function courtPoints(rings,origin){
  return rings.flat().map(([x,y])=>new T.Vector3(x,0,-y).add(origin))
}
