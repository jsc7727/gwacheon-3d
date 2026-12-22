import assert from 'node:assert/strict'
import {routes} from '../overview-motion.js'
import {appearance} from './appearance.js'
import {crossingRoutes} from './crossings.js'
import {residentIdentity} from './identity.js'
import {itineraryPeople} from './itinerary.js'

const people=routes().filter(r=>!r.car)
people.push(...crossingRoutes(people.length))
const names=new Set(itineraryPeople.map(p=>p.name)),ids=new Set(),jobs=new Set(),counts={}
const {residentIdentity:again}=await import('./identity.js?repeat')
for(const route of people)for(let slot=0;slot<route.count;slot++){
  const look=appearance(route.index,slot)
  const resident=residentIdentity(route,slot,look)
  const {id,name,job,day,matchM}=resident
  assert.equal(id,'p-'+route.index+'-'+slot)
  assert(!ids.has(id))
  assert.match(name,/^[가-힣]{3}$/)
  assert(!names.has(name),name)
  assert(job&&itineraryPeople.includes(day)&&resident.illustrative)
  assert(Number.isFinite(matchM)&&matchM>=0)
  assert.equal(residentIdentity(route,slot),resident)
  assert.deepEqual(again(route,slot,look),resident)
  const atOffice=residentIdentity(route,slot,look,day.office)
  assert.equal(atOffice.matchM,0)
  assert.equal(atOffice.name,name)
  assert.equal(atOffice.id,id)
  ids.add(id);names.add(name);jobs.add(job)
  counts[day.id]=(counts[day.id]??0)+1
}
assert.equal(ids.size,480)
assert.equal(names.size,484)
assert.equal(Object.keys(counts).length,4)
assert.throws(()=>residentIdentity(people[0],-1),RangeError)
console.log({ids:ids.size,uniqueNames:names.size,jobs:jobs.size,counts})
