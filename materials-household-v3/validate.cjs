const fs = require('fs');
const validator = require('gltf-validator');
(async () => {
  const paths = fs.readdirSync('models').filter(n=>n.endsWith('.glb'));
  if (paths.length !== 14) throw Error('missing model');
  for (const name of paths) {
    const bytes = new Uint8Array(fs.readFileSync('models/'+name));
    const {issues} = await validator.validateBytes(bytes,{maxIssues:1000});
    console.log(name,issues.numErrors,issues.numWarnings,issues.numInfos);
    if (issues.numErrors || issues.numWarnings) {
      console.error(issues.messages.slice(0,3));
      process.exitCode=1;
    }
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
