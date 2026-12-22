// Prepare one bounded source update in the independent Sites checkout.
// Upload each source commit with the Sites workflow helper. Only publish
// the final archive after comparing the full release with the tested dist.
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {readdirSync,readFileSync,copyFileSync,statSync,lstatSync,unlinkSync,realpathSync} from 'node:fs'
import assert from 'node:assert/strict'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'

const web=fileURLToPath(new URL('./dist/', import.meta.url))
const site=resolve(fileURLToPath(new URL('../sites-gwacheon/', import.meta.url)))
const output=join(site,'dist')
const manifest=JSON.parse(readFileSync(join(site,'.openai/hosting.json')))
assert.equal(manifest.project_id,'appgprj_6b20ed19f4e081919b19c5eae8df4acd')
assert.equal(manifest.static.directory,'dist')
const git=(...args)=>execFileSync('git',args,{cwd:site,encoding:'utf8'}).trim()
assert.equal(realpathSync(git('rev-parse','--show-toplevel')),realpathSync(site))
assert.equal(git('status','--porcelain'),'','Reconcile the Sites checkout before staging another batch.')
const hash=file=>createHash('sha256').update(readFileSync(file)).digest('hex')
function collect(root){
  const files=new Map()
  for(const name of readdirSync(root,{recursive:true})){
    const path=join(root,name),st=lstatSync(path)
    if(st.isDirectory())continue
    assert.ok(st.isFile()&&!st.isSymbolicLink())
    assert.ok(['index.html','survey.html','road-review.html','galhyeon.html','guide.html','seasons.html','seasons.jpg','llms.txt','_headers','sitemap.xml','robots.txt','gwacheon-3d.jpg'].includes(name)||/^assets\/[A-Za-z0-9_.-]+$/.test(name),name)
    files.set(name,hash(path))
  }
  return files
}
const before=collect(output),after=collect(web)
const size=[...after.keys()].reduce((n,key)=>n+statSync(join(web,key)).size,0)
assert.ok(size < 256*1024**2,'Sites expanded archive limit exceeded; check compressed models before staging')
const changed=[...after.keys()].filter(name=>before.get(name)!==after.get(name))
const stale=[...before.keys()].filter(name=>!after.has(name))
const sizeOf=name=>statSync(join(web,name)).size
const budget=49*1024*1024
const allBytes=changed.reduce((n,k)=>n+sizeOf(k),0)
const ready=allBytes<=budget
// Unreferenced new content hashes first. Keep the previous entry points
// intact until the last commit. Do not publish the intermediate commits.
let added=0
for(const name of changed.sort()){
  if(!ready&&(before.has(name)||!name.startsWith('assets/')||added+sizeOf(name)>budget))continue
  copyFileSync(join(web,name),join(output,name))
  added+=sizeOf(name)
}
if(ready){
  for(const name of stale){
    assert.ok(name.startsWith('assets/'),'Refusing to remove a non-asset file')
    unlinkSync(join(output,name))
  }
  assert.deepEqual(collect(output),after)
}else assert.ok(added>0,'No immutable assets could be staged.')
console.log(JSON.stringify({ready,added,bytesRemaining:allBytes-added,files:after.size}))
