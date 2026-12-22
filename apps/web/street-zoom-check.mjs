import assert from 'node:assert/strict'
import {streetScale,zoomGuide} from './street-zoom.js'

for(const [w,h] of [[320,640],[390,844],[844,390],[1200,745],[1920,1080]]){
  const width=Math.max(2010,1380*w/h),limit=Math.min(52,w*.079)
  const state=zoom=>streetScale(width,zoom,w)
  assert.ok(!state(width/(limit+.01)).enter)
  assert.ok(state(width/(limit-.01)).enter)
  assert.equal(state(.45).progress,0)
  assert.equal(state(190).progress,1)
  for(const factor of [1.35,1.052,2.9]){
    let seen=false,last=0
    for(let zoom=.92;zoom<=190;zoom*=factor){
      const s=state(zoom)
      assert.ok(s.progress>=last&&s.progress<=1)
      last=s.progress
      if(s.enter){
        assert.ok(seen&&s.preload)
        break
      }
      if(s.near)seen=true
    }
    assert.equal(last,1)
  }
}
const label={textContent:''}
const el={hidden:true,querySelector:()=>label,style:{setProperty(name,v){this[name]=v}}}
const button={setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}}
const guide=zoomGuide(el,button)
guide.sync(true,1)
assert.equal(button['aria-describedby'],'streetDescription')
const initial=streetScale(2010,1.35,1024)
guide.show(initial)
assert.ok(!el.hidden&&label.textContent.includes('거리뷰'))
guide.sync(true,1.35)
assert.ok(!el.hidden)
guide.sync(true,1)
assert.ok(el.hidden)
guide.show(initial)
assert.ok(el.hidden)
const near=streetScale(2010,29,1024)
guide.show(near)
assert.ok(!el.hidden&&label.textContent.includes('조금 더'))
assert.equal(Number(el.style['--toward-street']),near.progress)
guide.sync(false,30)
assert.ok(el.hidden&&!button['aria-describedby'])
console.log('Street zoom thresholds, progress, repeat hints and mode changes passed')
