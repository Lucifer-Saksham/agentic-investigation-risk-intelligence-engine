import {readdirSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
const tests=readdirSync(new URL('.',import.meta.url)).filter(name=>/^.+\.test\.mjs$/.test(name)).sort()
if(!tests.length)throw new Error('No frontend unit tests found')
const result=spawnSync(process.execPath,['--test',...tests],{cwd:new URL('.',import.meta.url),stdio:'inherit'})
if(result.error)throw result.error
process.exit(result.status??1)
