import {loadRig} from '../walk/rig.js'
import {createCrowd} from './crowd.js'

export async function loadCrowd(scene,compact){
  const rig=(await loadRig()).clone(true)
  return createCrowd(scene,rig,compact?8:14)
}
