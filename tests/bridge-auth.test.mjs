import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';

const bridge = fileURLToPath(new URL('../plugin/bridge.mjs', import.meta.url));
for (const [status, failAt, expected] of [[401,1,'AUTH_BEFORE_OPERATION'], [401,3,'AUTH_DURING_OPERATION'], [403,1,undefined], [404,1,undefined]]) {
  test(`HTTP ${status} on request ${failAt}`, () => {
    const mock = `let calls=0; globalThis.fetch=async()=>++calls===${failAt}
      ? new Response('private-response-body',{status:${status}})
      : Response.json(calls===1?{private:true,permissions:{push:true}}:{login:'owner'})`;
    const result = spawnSync(process.execPath,['--import','data:text/javascript,'+encodeURIComponent(mock),bridge],{
      input:JSON.stringify({repo:'owner/box',tool:'connect',args:{},token:'synthetic-test-token'}),encoding:'utf8'
    });
    assert.equal(result.status,1);
    assert.equal(JSON.parse(result.stdout).code,expected);
    assert.doesNotMatch(result.stdout+result.stderr,/synthetic-test-token|private-response-body/);
  });
}
