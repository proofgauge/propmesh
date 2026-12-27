const fs=require('node:fs')
const path=require('node:path')
const validator=require('gltf-validator')
const dir=process.argv[2] || path.join(__dirname,'examples')
;(async()=>{
  for (const f of fs.readdirSync(dir,{recursive:true}).filter(f=>f.endsWith('.glb'))){
    const r=await validator.validateBytes(new Uint8Array(fs.readFileSync(path.join(dir,f))),{uri:f})
    const issues=r.issues
    console.log(f,issues.numErrors,'errors',issues.numWarnings,'warnings')
    if (issues.numErrors || issues.numWarnings){
      console.log(issues.messages.filter(m=>m.severity<2).slice(0,3))
      process.exitCode=1
    }
  }
})()
