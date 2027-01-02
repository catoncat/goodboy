// Compare WASI and native command output as byte strings, including errors.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const run = require('../../tools/wasm/stdio.js');
const tmp = process.argv[2];
const fatal = Buffer.from([0x41, 0, 0x2b, 0x42, 0x0a]);
function compare(name, cases) {
  const exe = path.join(tmp, name);
  const mod = new WebAssembly.Module(readFileSync(exe + '.wasm'));
  for (const [args, input = ''] of cases) {
    const ref = spawnSync(exe, args, { input, maxBuffer: 16 << 20 });
    if (ref.error) throw ref.error;
    const reply = run(mod, args, input);
    assert.equal(reply.code, ref.status);
    assert.ok(ref.stdout.equals(reply.stdout), name + ' stdout');
    assert.ok(ref.stderr.equals(reply.stderr), name + ' stderr');
    assert.deepEqual(run(mod, args, input), reply);
  }
  console.log(name, cases.length, 'paired runs');
}
compare('bytes', [[['7', '12'], fatal], [['-10', '315'], 'a'.repeat(100000) + '\n'], [['3', 'x']], [[], '']]);
compare('calc', [[[], '7 * 6\n1 / 0\n(2 - 7) * 8\n']]);
compare('estuary', [[[37,224,0,2]], [[37,224,0,2,54,1,37,2125]], [[32,56,1,2,9,0,3,14]], [[7,0,0,0]]]);
const restricted = new WebAssembly.Module(readFileSync(path.join(tmp, 'limits.wasm')));
for (const [arg, reason] of [['time', 'process CPU clock'], ['file', 'temporary files']]) {
  const reply = run(restricted, [arg]);
  assert.equal(reply.code, 2);
  assert.ok(Buffer.from(reply.stderr).toString().includes(reason));
}
console.log('Unsupported calls failed explicitly');
