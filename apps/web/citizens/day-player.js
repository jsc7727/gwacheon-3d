import {itineraryPeople,sampleItinerary} from './itinerary.js'
import {sampleReturnBus} from '../transit/return-service.js'
import {sampleBus} from '../transit/service.js'
import {queueVisitors} from '../transit/queue.js'
import {appearance} from './appearance.js'
import {clock} from '../climate.js'

// A short film-like clock spends time on each walk and compresses the
// hours indoors. Seeking always uses the same verified exterior tracks.
export function timeline(day){
  let duration=0
  const legs=day.schedule.map((leg,i)=>{
    const start=duration
    const seconds=(leg.end-leg.start)*3600
    const size=leg.activity==='walk'?Math.max(6,Math.min(26,Math.sqrt(seconds)*.94)):
      leg.activity==='bus'?24:leg.activity==='work'?4:leg.activity==='home'?(i===0?1.5:3):4.5
    duration+=size
    return {leg,start,size}
  })
  function at(t){
    const s=Math.min(Math.max(0,t),duration)
    const {leg,start,size}=legs.find(x=>s<x.start+x.size)??legs.at(-1)
    const hr=leg.start+(leg.end-leg.start)*(s-start)/size
    // Keep a morning and evening residential shot rather than spanning
    // the entire night in a couple of frames.
    return leg.activity==='home'?(leg.start===0?leg.end-.015:leg.start+.015):hr
  }
  function seek(h){
    const item=legs.find(x=>h<x.leg.end)??legs.at(-1)
    return item.start+item.size*Math.max(0,Math.min(1,(h-item.leg.start)/(item.leg.end-item.leg.start)))
  }
  const walks=legs.filter(x=>x.leg.activity==='walk')
  const [bus,rideHome]=legs.filter(x=>x.leg.activity==='bus')
  const afternoon=legs.findLast(x=>x.leg.activity==='work')
  const meal=legs.find(x=>x.leg.activity==='lunch')
  const chapters=[
    ['출근',walks[0]],
    ...(bus?[['출근차',bus]]:[]),
    ['점심',walks.filter(x=>x.start<meal.start).at(-1)],
    ['복귀',walks.find(x=>x.start>meal.start)],
    ['퇴근',walks.find(x=>x.start>afternoon.start)],
    ...(rideHome?[['귀가차',rideHome]]:[])
  ].map(([title,item])=>({title,stamp:clock(item.leg.start),at:item.start+Math.min(.5,item.size*.08)}))
  return {legs,duration,at,seek,chapters}
}

const characters=itineraryPeople.map((day,i)=>{
  const base=appearance(i+25,0)
  return {...day,look:{...base,style:day.style,hair:[4,0,1,5][i],face:['F','E','F','G'][i],scale:[.96,1,.94,.99][i]}}
})
export const featuredPeople=characters
export function sceneAt(day,hour,look,sourceId=null){
  const hero=sampleItinerary(day,hour)
  hero.look=look
  hero.sourceId=sourceId
  hero.queue=day.bus?queueVisitors(hour):[]
  hero.bus=hero.activity==='bus'?(hero.ride===day.returnBus?sampleReturnBus(hour):sampleBus(hour)):null
  if(hero.bus?.wait==='signal')hero.status='6번 버스 · 신호 대기'
  return hero
}
