// node search-check.mjs [--public] — static HTML checks; no JS execution,
// external video downloads, Google account or Search Console writes.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'

const origin='https://gwacheon-3d.gabialeo523.chatgpt.site'
const paths=['/','/guide','/seasons','/survey','/road-review','/galhyeon']
const files=['/robots.txt','/sitemap.xml','/llms.txt']
const urls=paths.map(path=>origin+path)
const dist=new URL('./dist/',import.meta.url)
const verification='db4139c2130c522850c1846830aecbef726170c9addde3f14e6ddab4156cabdb'
const naverVerification='2f5eae042a91192c027eedf07761c5ccbfae0c07357273df5fbbb0bf178e9d63'
const one=(items,reason)=>{
  assert.equal(items.length,1,reason+' (found '+items.length+')')
  return items[0]
}
const entities={amp:'&',quot:'"',apos:"'",lt:'<',gt:'>',nbsp:' ',middot:'·',ndash:'–',mdash:'—'}
const decode=s=>s.replace(/&(#x[\da-f]+|#\d+|\w+);/gi,(raw,k)=>k.startsWith('#')?
  String.fromCodePoint(k[1].toLowerCase()==='x'?parseInt(k.slice(2),16):Number(k.slice(1))):
  entities[k]??raw)
const visible=s=>decode(s.replace(/<[^>]*>/g,' ')).normalize('NFC').replace(/\s+/g,' ').trim()
const words=s=>visible(s).replace(/\s/g,'')
const types=(node,key)=>[node?.['@type']].flat().includes(key)
const attrs=tag=>Object.fromEntries(
  [...tag.matchAll(/([^\s=<>]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g)]
    .map(([,k,a,b,c])=>[k.toLowerCase(),decode(a??b??c).trim()]))
const tags=(s,key)=>[...s.matchAll(new RegExp('<'+key+'\\b[^>]*>','gi'))].map(m=>attrs(m[0]))
function absolute(s,why){
  assert(typeof s==='string'&&/^https:\/\//i.test(s),why)
  const u=new URL(s)
  assert(u.hostname&&!u.username&&!u.password,why)
  return s
}

function page(raw,path){
  const url=origin+path
  const graph=[]
  const html=raw.replace(/<!--[\s\S]*?-->/g,'')
    .replace(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi,(_,attributes,body)=>{
      if(attrs(attributes).type?.toLowerCase().split(';')[0].trim()==='application/ld+json'){
        let value
        try{value=JSON.parse(body)}catch{throw Error(path+' invalid JSON-LD')}
        for(const item of [value].flat())if(Array.isArray(item?.['@graph'])){
          assert.match(String(item['@context']),/^https?:\/\/schema\.org\/?$/,path+' @context')
          graph.push(...item['@graph'])
        }
      }
      return ''
    }).replace(/<(style|template)\b[^>]*>[\s\S]*?<\/\1\s*>/gi,'')
  const head=html.match(/<head\b[^>]*>([\s\S]*?)<\/head\s*>/i)?.[1]
  const body=html.match(/<body\b[^>]*>([\s\S]*?)<\/body\s*>/i)?.[1]
  assert(head&&body,path+' missing head/body')
  const meta=tags(head,'meta')
  function value(key){
    const values=meta.filter(a=>(a.property??a.name)?.toLowerCase()===key).map(a=>a.content)
    const v=one(values,path+' '+key)
    assert(v,path+' empty '+key)
    return v
  }
  const canonical=one(tags(head,'link').filter(a=>a.rel?.toLowerCase()==='canonical'),path+' canonical').href
  assert.equal(canonical,url,path+' canonical')
  const title=visible(one([...head.matchAll(/<title\b[^>]*>([\s\S]*?)<\/title>/gi)],path+' title')[1])
  assert(title&&visible(one([...body.matchAll(/<h1\b[^>]*>([\s\S]*?)<\/h1>/gi)],path+' h1')[1]),path+' empty heading')
  const description=value('description')
  const social=[value('og:title'),value('og:description'),absolute(value('og:image'),path+' og:image'),value('twitter:card')]
  assert(['summary_large_image','summary'].includes(social[3]),path+' twitter:card')
  assert.equal(value('og:url'),url,path+' og:url')
  if(path==='/'){
    assert.equal(createHash('sha256').update(value('google-site-verification')).digest('hex'),verification,'Changed Google verification')
    assert.equal(createHash('sha256').update(value('naver-site-verification')).digest('hex'),naverVerification,'Changed Naver verification')
  }
  for(const a of tags(html,'meta'))if(/^(robots|googlebot|bingbot|naverbot|yeti)$/i.test(a.name))
    assert.doesNotMatch(a.content??'',/\b(noindex|none)\b/i,path+' robots')
  const links=new Set()
  for(const {href,rel} of tags(body,'a')){
    if(!href||/\bnofollow\b/i.test(rel))continue
    const target=new URL(href,url)
    if(target.origin===origin&&paths.includes(target.pathname)&&target.pathname!==path)links.add(target.pathname)
  }
  assert(links.size,path+' has no cross-page navigation')
  const pages=graph.filter(n=>types(n,'WebPage')||types(n,'FAQPage'))
  assert(pages.length,path+' missing WebPage or FAQPage in @graph')
  for(const n of pages)if(n.url)assert.equal(n.url,url,path+' page.url')
  const resolve=n=>graph.find(v=>v['@id']&&v['@id']===n?.['@id'])??n
  let questions=0,video
  if(path==='/guide'){
    const faq=one(graph.filter(n=>types(n,'FAQPage')),path+' FAQPage')
    const displayed=words(body.replace(/<([\w-]+)\b[^>]*\s(?:hidden(?:\s*=\s*["']?hidden["']?)?|aria-hidden\s*=\s*["']?true["']?)(?=\s|>)[^>]*>[\s\S]*?<\/\1\s*>/gi,'')),seen=new Set()
    assert(Array.isArray(faq.mainEntity)&&faq.mainEntity.length>=6,path+' needs six questions')
    for(const ref of faq.mainEntity){
      const q=resolve(ref),answer=resolve(q.acceptedAnswer)
      assert(types(q,'Question')&&types(answer,'Answer'),path+' FAQ types')
      for(const s of [q.name,answer.text]){
        assert(typeof s==='string'&&words(s)&&displayed.includes(words(s)),path+' FAQ not visible: '+String(s).slice(0,60))
      }
      assert(!seen.has(words(q.name)),path+' repeated question')
      seen.add(words(q.name))
    }
    questions=seen.size
  }
  if(path==='/seasons'){
    const film=one([...new Set([...graph,...pages.flatMap(p=>p.mainEntity??[])]
      .map(resolve).filter(n=>types(n,'VideoObject')))],path+' VideoObject')
    video=absolute(film.contentUrl,path+' VideoObject.contentUrl')
    assert(film.name&&film.description&&Number.isFinite(Date.parse(film.uploadDate)),path+' video metadata')
    absolute([film.thumbnailUrl].flat()[0],path+' VideoObject.thumbnailUrl')
  }
  return {title,description,social,links,questions,video}
}

export function checkSearchData(input){
  const docs=paths.map(path=>page(input[path],path))
  for(const k of ['title','description'])assert.equal(new Set(docs.map(o=>o[k])).size,paths.length,'Duplicate '+k)
  const reachable=new Set(['/'])
  for(const path of reachable)for(const next of docs[paths.indexOf(path)].links)reachable.add(next)
  assert.deepEqual(reachable,new Set(paths),'Unreachable page')
  const robots=input['/robots.txt'].replace(/#[^\n]*/g,'')
  assert.match(robots,/^\s*user-agent:\s*\*\s*$/im)
  assert(robots.split(/\r?\n/).some(s=>s.replace(/^\s*sitemap:\s*/i,'').trim()===origin+'/sitemap.xml'),'Missing robots sitemap')
  assert.doesNotMatch(robots,/^\s*disallow:[ \t]*\/(?:\*)?[ \t]*$/im)
  const sitemap=input['/sitemap.xml'].replace(/<!--[\s\S]*?-->/g,'')
  assert.match(sitemap,/<urlset\b[^>]*xmlns:video=/i)
  const records=[...sitemap.matchAll(/<url\s*>([\s\S]*?)<\/url>/gi)]
  const locs=records.map(([,record])=>{
    const loc=decode(one([...record.matchAll(/<loc>([^<]+)<\/loc>/gi)],'sitemap loc')[1].trim())
    if(loc===origin+'/seasons'){
      const content=one([...record.matchAll(/<video:content_loc>([\s\S]*?)<\/video:content_loc>/gi)],'video:content_loc')
      assert.equal(decode(content[1].trim().replace(/^<!\[CDATA\[([\s\S]*)\]\]>$/,'$1')),docs[2].video,'Video URL differs from sitemap')
    }
    return loc
  })
  assert.deepEqual(locs.sort(),[...urls].sort(),'Expected six canonical sitemap URLs')
  const llms=input['/llms.txt']
  assert.match(llms,/^#\s+\S/m)
  const references=new Set([...llms.matchAll(/https:\/\/[^\s\])>]+/g)].map(m=>m[0]))
  for(const url of urls)assert(references.has(url),'llms.txt missing '+url)
  return docs
}

async function get(path){
  let res,url=new URL(path,origin)
  for(let hops=0;hops<4;hops++){
    assert.equal(url.origin,origin,path+' redirected off site')
    res=await fetch(url,{credentials:'omit',redirect:'manual',signal:AbortSignal.timeout(45000)})
    if(![301,302,303,307,308].includes(res.status))break
    await res.body?.cancel()
    const location=res.headers.get('location')
    assert(location,path+' redirect without Location')
    url=new URL(location,url)
  }
  assert.equal(res.status,200,path+' HTTP '+res.status)
  assert.doesNotMatch(res.headers.get('x-robots-tag')??'',/\b(noindex|none)\b/i,path+' header')
  if(!files.includes(path))assert.match(res.headers.get('content-type')??'',/text\/html/i,path+' content type')
  return res.text()
}

async function main(){
  const args=process.argv.slice(2)
  assert(args.length===0||args.length===1&&args[0]==='--public','Use --public or no arguments')
  const inputs=[...paths,...files]
  const file=path=>files.includes(path)?path.slice(1):(path==='/'?'index':path.slice(1))+'.html'
  const read=async fn=>Object.fromEntries(await Promise.all(inputs.map(async path=>[path,await fn(path)])))
  const local=checkSearchData(await read(path=>readFile(new URL(file(path),dist),'utf8')))
  console.log('Local search metadata, links, Google and Naver tags, robots, sitemap, llms and video passed',{pages:local.length,questions:local[1].questions})
  if(args.length){
    const live=checkSearchData(await read(get))
    for(const [i,doc] of live.entries())assert.deepEqual(doc,local[i],paths[i]+' deployed metadata')
    const aliases=['/?overview=street','/?walk=bridge','/?bridge=galhyeon',...paths.slice(1).map(p=>p+'.html?from=map')]
    for(const alias of aliases){
      const path=alias.split('?')[0].replace(/\.html$/,'')
      const doc=page(await get(alias),path)
      assert.equal(doc.title,local[paths.indexOf(path)].title,alias+' deployed title')
    }
    console.log('Public search metadata and canonical aliases passed',{pages:live.length,aliases:aliases.length})
  }
}

if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url)await main()
