import { execFile } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { isAbsolute, join } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { promisify } from 'node:util';
import { openLedger } from './ledger.mjs';

const root = import.meta.dirname;
const run = promisify(execFile);
const ledger = openLedger(join(root, 'media_ledger.sqlite'));
const requireMusic = createRequire(new URL('./music/package.json', import.meta.url));
const { McpServer } = requireMusic('@modelcontextprotocol/sdk/server/mcp.js');
const { StdioServerTransport } = requireMusic('@modelcontextprotocol/sdk/server/stdio.js');
const { z } = requireMusic('zod');

// These are the same two profiles checked by profile.ps1, including when launched from a different shell.
for (const [prefix, directory, port] of [
  ['FLOW_MCP', '.flow-mcp', '9333'], ['FLOW_MUSIC_MCP', '.flow-music-mcp', '9334'],
]) {
  process.env[prefix + '_HOME'] = join(homedir(), directory);
  process.env[prefix + '_CDP_PORT'] = port;
  delete process.env[prefix + '_CHROME'];
}
const video = await import('./video/dist/core.js');
const music = await import('./music/dist/core.js');
const providers = {
  video: { core: new video.LocalCore(), chrome: await import('./video/dist/chrome.js') },
  music: { core: new music.LocalMusicCore(), chrome: await import('./music/dist/chrome.js') },
};

async function inspectProfile(kind) {
  const shell = join(process.env.SystemRoot, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe');
  const args = ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'RemoteSigned', '-File', join(root, 'profile.ps1'), kind];
  const { stdout } = await run(shell, args, { windowsHide: true, timeout: 20_000 });
  return stdout.trim();
}

async function readAccount(kind, models = false) {
  let profile = await inspectProfile(kind);
  if (profile === 'closed') {
    await providers[kind].chrome.getBrowser();
    profile = await inspectProfile(kind);
  }
  if (profile !== 'ready') throw new Error('Could not verify the dedicated Chrome profile.');
  const response = await providers[kind].core.status({ detailed: true, models });
  const account = response.flow ?? response.flow_music;
  const url = new URL(account.url);
  const site = kind === 'video' ? ['flow.google.com', 'labs.google'] : ['flowmusic.app', 'www.flowmusic.app'];
  const onSite = url.protocol === 'https:' && site.includes(url.hostname);
  return {
    kind, site: url.origin, signed_in: onSite && account.signedIn,
    project_open: account.inProject, plan: account.plan ?? null,
    account_mask: onSite && account.signedIn ? account.account_mask ?? null : null,
    visible_models: onSite && account.signedIn ? account.visible_models ?? [] : [],
    selected_model: onSite && account.signedIn ? account.selected_model ?? null : null,
    credits: onSite && account.signedIn && Number.isSafeInteger(account.credits_remaining) && account.credits_remaining >= 0
      ? account.credits_remaining : null,
  };
}

function accountBalance(account, expectedMask) {
  if (expectedMask && account.account_mask !== expectedMask) throw new Error('专用 Chrome 的网页账户未核实为 ' + expectedMask);
  if (!account.signed_in || account.project_open === false || account.credits === null) {
    throw new Error('需要在专用 Chrome 完成人工登录并读到网页余额。视频还须进入 Flow 项目。');
  }
  return account.credits;
}

async function recordReview(id, kind, error, after = null, files, expectedMask) {
  let idle = false;
  try {
    const queue = await providers[kind].core.wait({ timeout_seconds: 0 });
    idle = !queue.jobs.some(job => ['running', 'queued'].includes(job.status));
    if (idle && after === null) after = accountBalance(await readAccount(kind), expectedMask);
  } catch { /* Keep the original ID and hold the queue until the account can be checked. */ }
  ledger.observe(id, after, (idle ? 'review: ' : 'pending: ') + error.message, files);
}

async function collect(id, kind, upstreamId, expectedMask) {
  let after = null;
  let job;
  try {
    do {
      const result = await providers[kind].core.wait({ job_ids: [upstreamId], timeout_seconds: 30 });
      job = result.jobs.find(item => item.id === upstreamId);
      if (!job) throw new Error('Original upstream ID is missing. Inspect the project or music library.');
    } while (['queued', 'running'].includes(job.status));
    after = accountBalance(await readAccount(kind), expectedMask);
    if (job.status !== 'done') {
      const reason = String(job.error ?? job.note ?? '').replace(/(https?:\/\/[^?\s]+)\?[^\s]*/gi, '$1').slice(0, 1200);
      throw new Error('Upstream ' + upstreamId + ' reported ' + job.status + '. ' + reason);
    }
    const change = ledger.get(id).before - after;
    const expected = kind === 'video' ? job.credits : job.credits_spent;
    if (change < 0 || (Number.isSafeInteger(expected) && change !== expected)) {
      throw new Error('The observed balance change needs reconciliation with the original job.');
    }
    ledger.finish(id, after, 'done', job.files);
  } catch (error) {
    await recordReview(id, kind, error, after, job?.files, expectedMask);
  }
}

function ownerRunning(row) {
  if (!Number.isSafeInteger(row.owner_pid) || row.owner_pid <= 0) return false;
  try { process.kill(row.owner_pid, 0); return true; }
  catch (error) { if (error.code === 'ESRCH') return false; throw error; }
}

async function submit(kind, args, blocking = false) {
  const id = args.request_id;
  let previous = ledger.get(id);
  if (previous) {
    if (previous.kind !== kind) throw new Error('Request ID already belongs to the other service.');
    while (blocking && previous && !['done', 'failed'].includes(previous.phase) && !previous.status && ownerRunning(previous)) {
      await delay(750);
      previous = ledger.get(id);
    }
    if (!previous) throw new Error('The original preflight ended without submission. Check the original request ID.');
    return previous;
  }
  const active = ledger.active();
  if (active) throw new Error('先核对已有任务 ' + active.id + '（' + active.phase + '）。');
  const remaining = blocking ? ledger.cooldownRemaining() : 0;
  if (remaining > 0) await delay(remaining);
  ledger.reserve(id, kind);
  const expectedMask = blocking ? '24***@qq.com' : undefined;
  try {
    const before = accountBalance(await readAccount(kind), expectedMask);
    if (!before) throw new Error('账户余额为 0。');
    ledger.start(id, before);
    let response;
    if (kind === 'video') {
      const { request_id, project, output_dir, ...scene } = args;
      response = await providers.video.core.generate({
        project, output_dir, scenes: [{ ...scene, type: 'video', variants: 1, retries: 0, max_credits: Math.min(before, scene.max_credits) }],
      });
    } else {
      const { request_id, project, output_dir, format, max_total_credits, ...track } = args;
      response = await providers.music.core.generate({
        project, output_dir, format, tracks: [{ ...track, download_all_takes: true }],
        max_total_credits, max_credits_per_prompt: max_total_credits,
      });
    }
    const upstreamId = response.jobs?.length === 1 && response.jobs[0].id;
    if (!upstreamId) throw new Error('No single upstream job ID returned.');
    ledger.attach(id, upstreamId);
    const completion = collect(id, kind, upstreamId, expectedMask);
    if (blocking) await completion;
    else void completion.catch(error => console.error('Ledger reconciliation failed:', error.message));
    return ledger.get(id);
  } catch (error) {
    if (ledger.get(id).phase === 'checking') {
      ledger.abandon(id);
      throw error;
    }
    await recordReview(id, kind, error, null, undefined, expectedMask);
    return ledger.get(id);
  }
}

const kindSchema = z.enum(['video', 'music']);
const idSchema = z.string().trim().min(1).max(120).describe('Stable ID for this one intended generation. Reuse it after timeouts.');
const projectSchema = z.string().trim().min(1).max(100).refine(s => !/^\.+$/.test(s), 'Use a project name');
const server = new McpServer({ name: 'google-flow-local', version: '1.0.0' });
function addTool(name, description, inputSchema, fn, readOnly = false) {
  server.registerTool(name, { description, inputSchema, annotations: { readOnlyHint: readOnly } }, async args => {
    const answer = await fn(args);
    return { content: [{ type: 'text', text: JSON.stringify(answer) }] };
  });
}

async function status(kind) {
  const active = ledger.active();
  if (active) return { active, note: '已有未对账任务，暂停操作浏览器。' };
  const id = 'status-' + randomUUID();
  ledger.reserve(id, kind, true);
  try { return await readAccount(kind, true); }
  finally { ledger.abandon(id); }
}
addTool('flow_status', '查看指定专用 Chrome 的登录状态及实读余额。', { kind: kindSchema }, ({ kind }) => status(kind), true);
addTool('flow_job', '用原始请求 ID 查看持久化任务、上游 ID、前后余额及文件。', { request_id: idSchema }, ({ request_id }) =>
  ledger.get(request_id) ?? { found: false }, true);
const destination = z.string().refine(isAbsolute, 'output_dir must be an absolute directory').optional();
const videoInput = {
  output_dir: destination,
  request_id: idSchema, project: projectSchema, prompt: z.string().trim().min(1), max_credits: z.number().int().nonnegative(),
  model: z.string().optional(), duration: z.number().int().min(3).max(15).optional(),
  aspect_ratio: z.enum(['16:9', '9:16', '4:3']).optional(), resolution: z.enum(['360p', '720p', '1080p']).optional(),
  reference_images: z.array(z.string().min(1)).max(3).optional(),
  first_frame: z.string().optional(), last_frame: z.string().optional(),
};
const musicInput = {
  request_id: idSchema, project: projectSchema, prompt: z.string().trim().min(1), output_dir: destination,
  max_total_credits: z.number().int().positive().optional(), model: z.enum(['Lyria 3.5', 'Lyria 3 Pro']).optional(),
  format: z.enum(['wav', 'mp3', 'm4a', 'stems', 'video']).default('wav'), instrumental: z.boolean().default(false),
  title: z.string().max(120).optional(), lyrics: z.string().optional(), bpm: z.number().int().min(30).max(300).optional(),
  length: z.string().max(32).optional(),
};
function runRequest(kind, input, blocking) {
  const args = z.object(kind === 'video' ? videoInput : musicInput).strict().parse(input);
  if (args.reference_images?.length && (args.first_frame || args.last_frame)) throw new Error('Flow 要求参考素材和首尾帧二选一。');
  return submit(kind, args, blocking);
}
addTool('flow_generate_video', '使用会员积分生成一个视频。同一意图请保留请求 ID。', videoInput, args => runRequest('video', args, false));
addTool('flow_generate_music', '使用音乐积分提交一首歌。设置上限时必须有网页报价。', musicInput, args => runRequest('music', args, false));

const [command, arg, outcome, recoveredFile] = process.argv.slice(2);
async function fetchMusicStems(input) {
  const {request_id:id,song_id,output_dir} = z.object({
    request_id:idSchema, song_id:z.string().uuid(), output_dir:z.string().refine(isAbsolute),
  }).strict().parse(input);
  const existing = ledger.get(id);
  if (existing) {
    if (existing.kind !== 'music' || existing.upstream_id && existing.upstream_id !== song_id) throw new Error('Stems request collision');
    return existing;
  }
  if (ledger.active()) throw new Error('Another music or video job is active');
  await delay(ledger.cooldownRemaining());
  ledger.reserve(id,'music');
  try {
    const before = accountBalance(await readAccount('music'),'24***@qq.com');
    ledger.start(id,before);
    ledger.attach(id,song_id);
    const {downloadSongStemArchive} = await import('./music/dist/flow-music.js');
    const files = await downloadSongStemArchive(song_id, output_dir);
    const after = accountBalance(await readAccount('music'),'24***@qq.com');
    if (after > before) throw new Error('Stem export balance increased; reconcile original job.');
    ledger.finish(id,after,'done',files);
  } catch (err) {
    if (ledger.get(id).phase === 'checking') { ledger.abandon(id); throw err; }
    await recordReview(id,'music',err,null,undefined,'24***@qq.com');
  }
  return ledger.get(id);
}
if (!command) {
  await server.connect(new StdioServerTransport());
} else {
  try {
    if (command === 'status') console.log(JSON.stringify(await status(kindSchema.parse(arg))));
    else if (command === 'job') console.log(JSON.stringify(ledger.get(arg) ?? { found: false }));
    else if (command === 'run-video' || command === 'run-music' || command === 'music-stems') {
      if (!arg) throw new Error('Pass JSON, @file, or - to read JSON from stdin.');
      const json = arg === '-' ? readFileSync(0, 'utf8') : arg.startsWith('@') ? readFileSync(arg.slice(1), 'utf8') : arg;
      const input = JSON.parse(json.replace(/^\uFEFF/, ''));
      const row = command === 'music-stems' ? await fetchMusicStems(input) : await runRequest(command.slice(4), input, true);
      const credits_spent = row.before === null || row.after === null ? null : row.before - row.after;
      console.log(JSON.stringify({ ...row, credits_spent }));
      process.exitCode = row.phase === 'done' ? 0 : 2;
    }
    else if (command === 'settle') {
      // Local operator recovery after checking the original job in the dedicated project/library.
      const row = ledger.active();
      if (!row || row.id !== arg || !['done', 'failed', 'unsubmitted'].includes(outcome)) throw new Error('Check the active request ID and outcome.');
      if (ownerRunning(row) && !row.status?.startsWith('review:')) throw new Error('The original worker is still active.');
      const files = [...row.files];
      if (recoveredFile) {
        if (outcome !== 'done' || !['submitting', 'running'].includes(row.phase) || !isAbsolute(recoveredFile)) {
          throw new Error('A recovered file requires a submitted job, done, and an absolute media path.');
        }
        const file = statSync(recoveredFile);
        if (!file.isFile() || !file.size) throw new Error('Recovered media file is empty or unreadable.');
        const stream = row.kind === 'video' ? 'video' : 'audio';
        const probe = await run('ffprobe', ['-v','error','-select_streams',stream === 'video' ? 'V:0' : 'a:0',
          '-show_entries','stream=codec_type','-of','json',recoveredFile], { windowsHide:true, timeout:30_000 });
        if (JSON.parse(probe.stdout).streams?.[0]?.codec_type !== stream) throw new Error('Recovered file has no matching media stream.');
        if (!files.includes(recoveredFile)) files.push(recoveredFile);
      }
      if (row.phase === 'checking' && outcome === 'unsubmitted') ledger.abandon(arg);
      else ledger.finish(arg, accountBalance(await readAccount(row.kind), '24***@qq.com'), outcome, files);
      console.log(JSON.stringify(ledger.get(arg)));
    } else throw new Error('Expected status video|music, run-video/run-music JSON|@file|-, job ID, or settle ID done|failed|unsubmitted.');
    await new Promise(resolve => process.stdout.write('', resolve));
    process.exit(process.exitCode ?? 0);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
