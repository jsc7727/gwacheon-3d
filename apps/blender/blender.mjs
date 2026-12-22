import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'

const cwd = fileURLToPath(new URL('.',import.meta.url))
const mac = '/Applications/Blender.app/Contents/MacOS/Blender'
const bin = process.env.BLENDER || (existsSync(mac) ? mac : 'blender')
const [task,...options] = process.argv.slice(2)
const scripts = {realism:'daylight.py', model:'create.py', daylight:'daylight.py', export:'export.py', split:'split.py', package:'package_buildings.py', check:'check_buildings.py', basis:'fbx_basis.py'}

function run(name,params=[]) {
  const args = ['--background','--factory-startup','--disable-autoexec']
  if (!['package','model','check','basis'].includes(name)) args.push(['realism','daylight'].includes(name) ? 'Gwacheon.blend' : 'Gwacheon-Real.blend')
  args.push('--python-exit-code','1','--python',scripts[name])
  if (name==='realism') params=['--real',...params]
  if (params.length) args.push('--',...params)
  const result = spawnSync(bin,args,{stdio:'inherit',cwd})
  if (result.error) throw result.error
  return result.status ?? 1
}

// From the repository root: node apps/blender/blender.mjs buildings --only B_123 B_456
// The regular pnpm buildings script still runs all three stages independently.
function buildings() {
  if (!options.length) return run('split') || run('package') || run('check')
  const ids=options.slice(1).flatMap(value=>value.split(','))
  if (options[0]!=='--only' || !ids.length || ids.some(id=>!/^B_[0-9]+$/.test(id)) || new Set(ids).size!==ids.length) {
    throw new Error('Use buildings --only B_123 B_456 with unique building IDs')
  }
  const stage=mkdtempSync(join(cwd,'generated','.buildings-'))
  try {
    const args=['--stage',stage,'--only',...ids]
    return run('split',args) || run('package',args)
  } finally {
    rmSync(stage,{recursive:true,force:true})
  }
}

if (task==='export-map') {
  if (options.length) throw new Error('Use export-map without arguments')
  process.exitCode=run('export',['--map-only'])
} else if (task==='drafts') {
  if (options.length!==2 || !/^[a-z0-9-]+$/.test(options[0]) || !/^r[1-9][0-9]*$/.test(options[1])) {
    throw new Error('Use drafts <batch> r<number> with a new revision')
  }
  process.exitCode=run('realism',['--drafts',...options])
} else if (task==='buildings') {
  process.exitCode=buildings()
} else {
  if (!Object.hasOwn(scripts,task)||options.length) throw new Error('For a partial export use buildings --only B_123 B_456')
  process.exitCode=run(task)
  // Keep the city, exporter and FBX verifier out of memory at the same time.
  if (task==='export' && !process.exitCode) process.exitCode=run('basis')
}
