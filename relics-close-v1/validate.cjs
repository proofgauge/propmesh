const fs = require('fs');
const validator = require('gltf-validator');
(async () => {
  for (const [n] of require('./spec.json')) {
    const data = new Uint8Array(fs.readFileSync('models/' + n + '.glb'));
    const { issues } = await validator.validateBytes(data, {maxIssues:1000});
    console.log(n, issues.numErrors, issues.numWarnings, issues.numInfos);
    if (issues.numErrors || issues.numWarnings) {
      console.error(issues.messages);
      process.exitCode = 1;
    }
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
