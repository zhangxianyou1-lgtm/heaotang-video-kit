import { DatabaseSync } from 'node:sqlite';

const cooldownMs = 60_000;

function checkBalance(value) {
  if (!Number.isSafeInteger(value) || value < 0) throw new Error('Expected a nonnegative integer credit balance');
}

function nonempty(value) {
  return typeof value === 'string' && value.trim().length > 0;
}

function fileList(files) {
  if (!Array.isArray(files) || !files.every(nonempty)) throw new Error('Expected a list of file paths');
  return JSON.stringify(files);
}

function readRow(row) {
  return row ? { ...row, files: JSON.parse(row.files) } : null;
}

function requireChange(result, message) {
  if (result.changes !== 1) throw new Error(message);
}

export function openLedger(filename) {
  const db = new DatabaseSync(filename, { timeout: 5_000 });
  try {
    db.exec(`
    BEGIN IMMEDIATE;
    CREATE TABLE IF NOT EXISTS media_ledger (
      id TEXT PRIMARY KEY NOT NULL,
      kind TEXT NOT NULL CHECK (kind IN ('video','music')),
      phase TEXT NOT NULL CHECK (phase IN ('checking','submitting','running','done','failed')),
      before INTEGER, after INTEGER, upstream_id TEXT, status TEXT, owner_pid INTEGER,
      files TEXT NOT NULL DEFAULT '[]',
      created_at INTEGER NOT NULL, started_at INTEGER, finished_at INTEGER
    ) STRICT;
    CREATE UNIQUE INDEX IF NOT EXISTS media_ledger_single_active ON media_ledger ((1))
      WHERE phase IN ('checking','submitting','running');
    `);
    if (!db.prepare("SELECT 1 FROM pragma_table_info('media_ledger') WHERE name='owner_pid'").get()) {
      db.exec('ALTER TABLE media_ledger ADD COLUMN owner_pid INTEGER');
    }
    db.exec('COMMIT');
  } catch (error) {
    db.close();
    throw error;
  }
  const activeRow = db.prepare("SELECT * FROM media_ledger WHERE phase IN ('checking','submitting','running')");
  const byId = db.prepare('SELECT * FROM media_ledger WHERE id = ?');
  const reserve = db.prepare(`
    INSERT INTO media_ledger (id,kind,phase,created_at,owner_pid)
    SELECT ?,?,'checking',?,? WHERE ? OR NOT EXISTS
      (SELECT 1 FROM media_ledger WHERE finished_at > ?)
  `);
  const start = db.prepare("UPDATE media_ledger SET phase='submitting', before=?, started_at=? WHERE id=? AND phase='checking'");
  const attach = db.prepare("UPDATE media_ledger SET phase='running', upstream_id=? WHERE id=? AND phase='submitting'");
  const observe = db.prepare(`UPDATE media_ledger SET after=coalesce(?,after), status=?, files=coalesce(?,files)
    WHERE id=? AND phase IN ('submitting','running')`);
  const finish = db.prepare(`UPDATE media_ledger SET phase=?, status=?, after=coalesce(?,after), files=?, finished_at=?
    WHERE id=? AND phase IN ('submitting','running') AND coalesce(?,after) IS NOT NULL`);
  const abandon = db.prepare("DELETE FROM media_ledger WHERE id=? AND phase='checking'");

  return {
    get: id => readRow(byId.get(id)),
    active: () => readRow(activeRow.get()),
    cooldownRemaining() {
      const { last } = db.prepare('SELECT max(finished_at) AS last FROM media_ledger').get();
      return Math.max(0, (last ?? 0) + cooldownMs - Date.now());
    },
    reserve(id, kind, readOnly = false) {
      if (!nonempty(id) || !['video', 'music'].includes(kind)) throw new Error('Expected a job ID and kind video or music');
      const now = Date.now();
      requireChange(reserve.run(id, kind, now, process.pid, Number(readOnly), now - cooldownMs), 'Wait 60 seconds after the last reconciled job');
    },
    start(id, before) {
      checkBalance(before);
      requireChange(start.run(before, Date.now(), id), 'Job must be checking before submission');
    },
    attach(id, upstreamId) {
      if (!nonempty(upstreamId)) throw new Error('Expected a nonempty upstream job ID');
      requireChange(attach.run(upstreamId, id), 'Job must be submitting to attach its upstream ID');
    },
    observe(id, after, note, files) {
      if (after !== null) checkBalance(after);
      if (!nonempty(note)) throw new Error('Expected a nonempty diagnostic note');
      requireChange(observe.run(after, note, files == null ? null : fileList(files), id), 'Only a submitted job can record an observation');
    },
    finish(id, after, status, files = []) {
      if (after !== null) checkBalance(after);
      if (!['done', 'failed'].includes(status)) throw new Error('Expected terminal status done or failed');
      requireChange(finish.run(status, status, after, fileList(files), Date.now(), id, after),
        'Reconciliation requires a submitted job and an observed balance');
    },
    abandon(id) {
      requireChange(abandon.run(id), 'Only an unsubmitted reservation can be abandoned');
    },
    close: () => db.close(),
  };
}
