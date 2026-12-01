import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';
import { openLedger } from './ledger.mjs';

test('one durable reservation across processes, with balances and a 60-second cooldown', t => {
  const folder = mkdtempSync(join(tmpdir(), 'flow-ledger-'));
  const filename = join(folder, 'media_ledger.sqlite');
  let ledger = openLedger(filename);
  t.after(() => { ledger.close(); rmSync(folder, { recursive: true, force: true }); });
  const initialTime = Date.now();
  t.mock.method(Date, 'now', () => initialTime);
  ledger.reserve('video-1', 'video');
  assert.equal(ledger.get('video-1').owner_pid, process.pid);
  assert.throws(() => ledger.reserve('video-1', 'video'));
  assert.throws(() => ledger.start('video-1', -1));
  ledger.start('video-1', 100);
  assert.throws(() => ledger.abandon('video-1'));
  const second = spawnSync(process.execPath, ['--input-type=module', '-e', `
    import assert from 'node:assert/strict';
    import {openLedger} from ${JSON.stringify(new URL('./ledger.mjs', import.meta.url).href)};
    const ledger = openLedger(process.argv[1]);
    assert.equal(ledger.active().phase, 'submitting');
    assert.throws(() => ledger.reserve('music-1', 'music'));
    ledger.close();
  `, filename], { encoding: 'utf8' });
  assert.equal(second.status, 0, second.stderr);
  ledger.attach('video-1', 'upstream-video-id');
  ledger.close();
  ledger = openLedger(filename);
  assert.equal(ledger.active().upstream_id, 'upstream-video-id');
  assert.throws(() => ledger.finish('video-1', null, 'failed'));
  assert.throws(() => ledger.finish('video-1', 95, 'pending'));
  ledger.observe('video-1', 95, 'review');
  ledger.observe('video-1', null, 'review: receipt unavailable');
  assert.equal(ledger.active().status, 'review: receipt unavailable');
  assert.equal(ledger.active().after, 95);
  assert.throws(() => ledger.reserve('music-1', 'music'));
  ledger.finish('video-1', null, 'done', ['out.mp4']);
  const row = ledger.get('video-1');
  assert.deepEqual([row.kind, row.before, row.after, row.phase, row.files], ['video', 100, 95, 'done', ['out.mp4']]);
  assert.throws(() => ledger.finish('video-1', 92, 'failed'));
  assert.equal(ledger.active(), null);
  Date.now.mock.mockImplementation(() => initialTime + 59_999);
  assert.throws(() => ledger.reserve('music-1', 'music'));
  Date.now.mock.mockImplementation(() => initialTime + 60_000);
  assert.throws(() => ledger.reserve('video-1', 'video'));
  ledger.reserve('music-1', 'music');
  ledger.abandon('music-1');
  assert.equal(ledger.get('music-1'), null);
  ledger.reserve('music-1', 'music');
  ledger.start('music-1', 0);
  ledger.finish('music-1', 0, 'failed');
  assert.equal(ledger.get('music-1').status, 'failed');
  assert.throws(() => ledger.reserve('video-2', 'video'));
});

test('opens a prior ledger and preserves unresolved work without inventing an owner', t => {
  const folder = mkdtempSync(join(tmpdir(), 'flow-ledger-old-'));
  const filename = join(folder, 'media_ledger.sqlite');
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  let ledger = openLedger(filename);
  ledger.reserve('legacy', 'music');
  ledger.start('legacy', 20);
  ledger.close();
  const older = new DatabaseSync(filename);
  older.exec('ALTER TABLE media_ledger DROP COLUMN owner_pid');
  older.close();
  ledger = openLedger(filename);
  try {
    assert.equal(ledger.active().before, 20);
    assert.equal(ledger.active().owner_pid, null);
    assert.throws(() => ledger.reserve('new', 'music'));
  } finally { ledger.close(); }
});
