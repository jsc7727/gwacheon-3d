import {basename,resolve} from 'node:path'
import {readFileSync,writeFileSync} from 'node:fs'
import {reviewStatic} from './review-static.mjs'
import {metadata,pages,escape,faq} from './search-content.mjs'

const answerList=()=>faq.map(([id,q,a,label,url],i)=>
  '<section class="answer" id="'+id+'"><span aria-hidden="true">'+String(i+1).padStart(2,'0')+'</span><div>'+
  '<h2><a href="#'+id+'">'+escape(q)+'</a></h2><p>'+escape(a)+'</p><a class="go" href="'+escape(url)+'">'+escape(label)+' ↗</a></div></section>'
).join('\n')

// Never edit the signed-off standalone viewer or include a second runtime.
// Only replace its title in the published copy with a reversible head block.
const bridgeHead='<!--map-head-->\n'+metadata('/galhyeon')+'\n<!--/map-head-->'
function bridge(html){
  return html.replace(/<title>[^<]+<\/title>/,()=>bridgeHead)
}
export function searchPlugin(){
  return {
    name:'map-search',
    transformIndexHtml:{order:'pre',handler(html,{filename}){
      const name=basename(filename)
      const route=name==='index.html'?'/':'/'+name.replace(/\.html$/,'')
      if(!(route in pages)||route==='/galhyeon')return html
      if(route==='/guide')html=html.replace('<!--answers-->',answerList)
      if(route==='/survey'||route==='/road-review')html=reviewStatic(html,name)
      return html.replace(/<title>[^<]+<\/title>/,()=>metadata(route))
    }},
    configureServer(server){
      server.middlewares.use((req,res,next)=>{
        const path=req.url.split('?')[0]
        if(!['/galhyeon','/galhyeon.html'].includes(path))return next()
        res.setHeader('Content-Type','text/html; charset=utf-8')
        res.end(bridge(readFileSync(new URL('public/galhyeon.html',import.meta.url),'utf8')))
      })
    },
    writeBundle({dir}){
      const source=readFileSync(new URL('public/galhyeon.html',import.meta.url),'utf8')
      writeFileSync(resolve(dir,'galhyeon.html'),bridge(source))
    }
  }
}
