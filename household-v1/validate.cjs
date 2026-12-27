const fs = require('fs');
const validator = require('gltf-validator');
(async () => {
  let count=0;
  for (let i=1; i<=JSON.parse(fs.readFileSync('catalog.json')).length; i++) {
    for (const lod of ['near','far']) {
      const file = lod+'/'+String(i).padStart(2,'0')+'.glb';
      const bytes = new Uint8Array(fs.readFileSync(file));
      const {issues} = await validator.validateBytes(bytes,{maxIssues:1000});
      if (issues.numErrors || issues.numWarnings) {
        console.error(file,issues.numErrors,issues.numWarnings,issues.messages.slice(0,3));
        process.exitCode=1;
      }
      count++;
    }
  }
  console.log(count,'files checked');
})().catch(e=>{console.error(e);process.exitCode=1;});
