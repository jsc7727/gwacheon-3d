import {searchPlugin} from './search-plugin.mjs'
import {meshPlugin} from './mesh-plugin.mjs'
import {packedJsonPlugin} from './packed-json-plugin.mjs'
import { defineConfig } from 'vite'
import { fileURLToPath } from 'node:url'
import { rapierPlugin } from './rapier-plugin.mjs'
import { walkGridPlugin } from './walk-grid-plugin.mjs'
import { blendPlugin } from './blend-plugin.mjs'
import { bridgePlugin } from './bridge-plugin.mjs'

export default defineConfig({
  plugins: [searchPlugin(), meshPlugin(), packedJsonPlugin(), walkGridPlugin(), rapierPlugin(), blendPlugin(), bridgePlugin()],
  build: { rollupOptions: { input: {
    guide: fileURLToPath(new URL('guide.html',import.meta.url)),
    seasons: fileURLToPath(new URL('seasons.html',import.meta.url)),
    main: fileURLToPath(new URL('index.html',import.meta.url)),
    'road-review': fileURLToPath(new URL('road-review.html',import.meta.url)),
    survey: fileURLToPath(new URL('survey.html',import.meta.url))
  } } }
})
