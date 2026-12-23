// The job records (data/jobs.db, written by records.py in every hourly build) as the alert job reads them: read-only, opened for one
// run and closed, so the hourly upload can put a new file in place at any time.
import { DatabaseSync } from 'node:sqlite';
import { existsSync } from 'node:fs';

const FIELDS = ['slug', 'title', 'company', 'location', 'remote', 'salary', 'usd', 'places', 'cat', 'tags', 'first_seen_at', 'tg'];

export function openRecords(path) {
  const open = () => (existsSync(path) ? new DatabaseSync(path, { readOnly: true }) : null);
  return {
    // the newest first_seen_at among the records ('' when there are none); first_seen is the day of it, so only the last day is read
    watermark() {
      const db = open(); if (!db) return '';
      try {
        const row = db.prepare("SELECT MAX(json_extract(rec, '$.first_seen_at')) AS t FROM jobs WHERE first_seen = (SELECT MAX(first_seen) FROM jobs)").get();
        return (row && row.t) || '';
      } finally { db.close(); }
    },
    // the open jobs first seen after a moment (ISO time, UTC): the day is narrowed in SQL, the moment here. Only the fields a letter
    // needs leave SQLite, one row at a time: reading every whole record at once (rec, about 1.5 KB a job) ran out of memory in every
    // hourly run from 16 to 23 Dec 2026, when one alert's start lay weeks back and the window held most of the 900,000 open jobs.
    newSince(iso) {
      const db = open(); if (!db) return [];
      try {
        const out = [];
        const st = db.prepare(`SELECT json_object(${FIELDS.map((k) => `'${k}', rec -> '$.${k}'`).join(', ')}) AS r FROM jobs WHERE active = 1 AND first_seen >= ?`);
        const rows = typeof st.iterate === 'function' ? st.iterate(String(iso).slice(0, 10)) : st.all(String(iso).slice(0, 10));
        for (const { r } of rows) {
          let j; try { j = JSON.parse(r); } catch { continue; }
          if (!j.first_seen_at || j.first_seen_at <= iso) continue;
          out.push(Object.fromEntries(FIELDS.map((k) => [k, j[k] === null ? undefined : j[k]])));
        }
        return out;
      } finally { db.close(); }
    },
    // one open job by the address of its page, or null (the invitations of a Premium boost look their job up here)
    bySlug(slug) {
      const db = open(); if (!db) return null;
      try {
        const row = db.prepare('SELECT rec FROM jobs WHERE slug = ? AND active = 1').get(String(slug));
        let j = null; try { j = row ? JSON.parse(row.rec) : null; } catch {}
        return j ? Object.fromEntries(FIELDS.map((k) => [k, j[k]])) : null;
      } finally { db.close(); }
    },
  };
}
