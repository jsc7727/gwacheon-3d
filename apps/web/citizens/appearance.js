import {Color} from 'three'
import {profile} from './profiles.js'

// Shared by the map, the third-person camera and the first-person camera.
// The key is the original route and departure slot, not its visible index.
const palette=new Map()
export function appearance(index,slot){
  const p=profile(index,slot)
  if(!palette.has(p))palette.set(p,{
    ...p,jacket:new Color(p.coat),trousers:new Color(p.pants),hands:new Color(p.skin),
    hairTint:new Color(p.hairColor),detail:new Color(p.accent)
  })
  return palette.get(p)
}
