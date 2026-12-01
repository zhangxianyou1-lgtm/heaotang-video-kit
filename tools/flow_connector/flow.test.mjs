import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, mkdtempDisposableSync, readdirSync, readFileSync, symlinkSync, unlinkSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { setTimeout as delay } from 'node:timers/promises';

const requireMusic = createRequire(new URL('./music/package.json', import.meta.url));
const { Client } = requireMusic('@modelcontextprotocol/sdk/client/index.js');
const { StdioClientTransport } = requireMusic('@modelcontextprotocol/sdk/client/stdio.js');
const request = { request_id: 'video-1', project: 'fixture', prompt: 'fixture', max_credits: 20 };
const fake = `
  import { appendFileSync, existsSync, writeFileSync } from 'node:fs';
  import { setTimeout as delay } from 'node:timers/promises';
  const event = message => appendFileSync('events', message + '\\n');
  export class LocalCore {
    async status() {
      if (existsSync('reading') && existsSync('hold-read')) event('overlap');
      if (existsSync('hold-read')) {
        writeFileSync('reading', '');
        while (existsSync('hold-read')) await delay(10);
      }
      const balance = existsSync('charged') ? 90 : 100;
      event('balance ' + balance);
      return {flow: {url:'https://flow.google.com/project/fixture', signedIn:true, inProject:true, account_mask:'24***@qq.com', credits_remaining:balance}};
    }
    async generate(args) {
      writeFileSync('payload', JSON.stringify(args));
      if (existsSync('reading') && existsSync('hold-read')) event('overlap');
      event('submit'); writeFileSync('charged', '');
      return {jobs:[{id:'upstream-1'}]};
    }
    async wait({job_ids}) {
      if (!job_ids) { event('check queue'); return {jobs:[]}; }
      while (existsSync('hold-job')) await delay(10);
      if (existsSync('wait-error')) throw Error('original job unavailable');
      return {jobs:[{id:'upstream-1',status:'done',credits:10,files:['fixture.mp4']}]};
    }
  }
  export class LocalMusicCore extends LocalCore {
    async status() {
      const {flow} = await super.status();
      return {flow_music: {...flow, url:'https://www.flowmusic.app/session'}};
    }
  }
`;

async function eventually(check) {
  const deadline = Date.now() + 10_000;
  while (Date.now() < deadline) {
    const value = await check();
    if (value) return value;
    await delay(30);
  }
  assert.fail('fixture condition timed out');
}

function fixture(t) {
  const temp = mkdtempDisposableSync(join(tmpdir(), 'flow-test-'));
  const path = name => join(temp.path, name);
  const clients = [];
  t.after(async () => {
    await Promise.all(clients.map(client => client.close()));
    temp.remove();
  });
  for (const name of ['flow.mjs', 'ledger.mjs']) copyFileSync(join(import.meta.dirname, name), path(name));
  writeFileSync(path('profile.ps1'), "'ready'");
  for (const kind of ['video', 'music']) {
    mkdirSync(path(kind + '/dist'), { recursive:true });
    writeFileSync(path(kind + '/package.json'), '{"type":"module"}');
    writeFileSync(path(kind + '/dist/core.js'), fake);
    writeFileSync(path(kind + '/dist/chrome.js'), "export function getBrowser() { throw Error('fixture cannot launch Chrome'); }");
  }
  symlinkSync(join(import.meta.dirname, 'music/node_modules'), path('music/node_modules'), 'junction');
  return {
    path, events: () => readFileSync(path('events'), 'utf8').trim().split('\n'),
    async cli(command, payload, useFile = false) {
      if (useFile) writeFileSync(path('request.json'), '\uFEFF' + JSON.stringify(payload));
      const child = spawn(process.execPath, [path('flow.mjs'), command, useFile ? '@request.json' : '-'], { cwd: temp.path, windowsHide: true });
      const out = [], err = [];
      child.stdout.on('data', data => out.push(data));
      child.stderr.on('data', data => err.push(data));
      child.stdin.end(useFile ? '' : JSON.stringify(payload));
      const code = await new Promise((resolve, reject) => { child.once('error', reject); child.once('close', resolve); });
      return { code, out: Buffer.concat(out).toString().trim(), err: Buffer.concat(err).toString().trim() };
    },
    async connect() {
      const client = new Client({ name:'fixture', version:'1' });
      clients.push(client);
      await client.connect(new StdioClientTransport({ command:process.execPath, args:[path('flow.mjs')], cwd:temp.path, stderr:'pipe' }));
      return async (name, args) => {
        const result = await client.callTool({ name, arguments:args });
        if (result.isError) throw Error(result.content[0].text);
        return JSON.parse(result.content[0].text);
      };
    },
  };
}

test('only one service submits; the same ID returns its original job and both observed balances', async t => {
  const f = fixture(t), call = await f.connect(), second = await f.connect();
  writeFileSync(f.path('hold-job'), '');
  const first = await call('flow_generate_video', request);
  assert.equal(first.upstream_id, 'upstream-1');
  assert.equal((await second('flow_generate_video', request)).upstream_id, first.upstream_id);
  await assert.rejects(second('flow_generate_music', {request_id:'music-1', project:'fixture', prompt:'fixture'}));
  unlinkSync(f.path('hold-job'));
  const done = await eventually(async () => {
    const row = await second('flow_job', {request_id:request.request_id});
    return row.phase === 'done' && row;
  });
  assert.deepEqual([done.before, done.after, done.files], [100, 90, ['fixture.mp4']]);
  assert.equal((await second('flow_generate_video', request)).phase, 'done');
  assert.deepEqual(f.events(), ['balance 100', 'submit', 'balance 90']);
});

test('blocking video CLI waits through reconciliation, accepts native 1080p and 4:3, and reuses the original ID', async t => {
  const f = fixture(t);
  const args = { ...request, output_dir: f.path('ep'), resolution: '1080p', aspect_ratio: '4:3' };
  writeFileSync(f.path('hold-job'), '');
  const running = f.cli('run-video', args);
  await eventually(() => existsSync(f.path('charged')));
  const following = f.cli('run-video', args, true);
  unlinkSync(f.path('hold-job'));
  for (const result of await Promise.all([running, following])) {
    assert.equal(result.code, 0, result.err);
    const row = JSON.parse(result.out);
    assert.deepEqual([row.phase, row.files, row.before, row.after, row.credits_spent], ['done', ['fixture.mp4'], 100, 90, 10]);
  }
  const payload = JSON.parse(readFileSync(f.path('payload'), 'utf8'));
  assert.equal(payload.output_dir, args.output_dir);
  assert.deepEqual([payload.scenes[0].resolution, payload.scenes[0].aspect_ratio, payload.scenes[0].retries], ['1080p','4:3',0]);
  assert.equal(f.events().filter(event => event === 'submit').length, 1);
});

test('blocking music CLI reports review without retrying an uncertain job', async t => {
  const f = fixture(t);
  writeFileSync(f.path('wait-error'), '');
  const args = {request_id:'bgm-01',project:'ep',prompt:'instrumental',instrumental:true,output_dir:f.path('music-output')};
  const first = await f.cli('run-music', args);
  const again = await f.cli('run-music', args, true);
  for (const result of [first, again]) {
    assert.equal(result.code, 2, result.err);
    assert.match(JSON.parse(result.out).status, /^review:/);
  }
  const payload = JSON.parse(readFileSync(f.path('payload'), 'utf8'));
  assert.equal(payload.tracks[0].instrumental, true);
  assert.equal(payload.output_dir, args.output_dir);
  assert.equal(f.events().filter(event => event === 'submit').length, 1);
  const recovered = f.path('original.wav');
  const settleArgs = [f.path('flow.mjs'), 'settle', args.request_id, 'done', recovered];
  const options = {cwd:f.path(''), windowsHide:true, encoding:'utf8', stdio:['ignore','pipe','pipe']};
  writeFileSync(recovered, 'not a media stream');
  assert.throws(() => execFileSync(process.execPath, settleArgs, options));
  execFileSync('ffmpeg', ['-v','error','-f','lavfi','-i','sine=duration=0.05','-y',recovered], options);
  const settled = JSON.parse(execFileSync(process.execPath, settleArgs, options));
  assert.deepEqual([settled.phase,settled.before,settled.after,settled.files], ['done',100,90,[recovered]]);
});

test('both connectors keep the isolated Chrome download in the requested job folder', async () => {
  const temp = mkdtempDisposableSync(join(import.meta.dirname, '.download-test-'));
  try {
    const { chromium } = requireMusic('playwright-core');
    const { chromeExecutable } = await import('./video/dist/chrome.js');
    const context = await chromium.launchPersistentContext(join(temp.path, 'profile'), { executablePath: chromeExecutable(), headless: true });
    try {
      const page = context.pages()[0];
      for (const [name, provider] of [['video', await import('./video/dist/flow.js')], ['music', await import('./music/dist/flow-music.js')]]) {
        const directory = join(temp.path, name);
        await provider.useOwnDownloadDir(page, directory);
        await page.setContent('<a download="check.txt" href="data:text/plain,local-proof">Download</a>');
        await page.getByText('Download').click();
        await eventually(() => readdirSync(directory).some(file => !file.endsWith('.crdownload') && readFileSync(join(directory, file), 'utf8') === 'local-proof'));
      }
    } finally { await context.close(); }
  } finally { temp.remove(); }
});

test('a concurrent process cannot operate the page during an account read', async t => {
  const f = fixture(t), reader = await f.connect(), sender = await f.connect();
  writeFileSync(f.path('hold-read'), '');
  const reading = reader('flow_status', {kind:'video'});
  await eventually(() => existsSync(f.path('reading')));
  const submission = sender('flow_generate_video', request).catch(() => null);
  await Promise.race([submission, delay(1500)]);
  unlinkSync(f.path('hold-read'));
  assert.equal((await reading).credits, 100);
  await submission;
  assert.ok(!f.events().includes('overlap'), 'another caller operated the page while a read was active');
});

test('an unavailable original job with an idle queue records the observed balance and stays under review', async t => {
  const f = fixture(t), call = await f.connect();
  writeFileSync(f.path('wait-error'), '');
  await call('flow_generate_video', request);
  const review = await eventually(async () => {
    const row = await call('flow_job', {request_id:request.request_id});
    return row.status?.startsWith('review:') && row;
  });
  assert.deepEqual([review.before, review.after, review.upstream_id], [100, 90, 'upstream-1']);
  await assert.rejects(call('flow_generate_video', {...request, request_id:'next'}));
  assert.deepEqual(f.events(), ['balance 100', 'submit', 'check queue', 'balance 90']);
});
