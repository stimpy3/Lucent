"""Saves live calls to Postgres (compose.yaml, db/schema.sql). Audio is never saved.

Writes wait in a queue on their own thread, so the database can be slow or stopped without touching a call.
"""
import logging
import os
from concurrent.futures import ThreadPoolExecutor

import psycopg
from psycopg.rows import dict_row

URL = os.environ.get("DATABASE_URL", "postgresql://lucent:lucent@127.0.0.1:5433/lucent")
STATES = ("calm", "stressed", "angry", "distressed", "resigned")
log = logging.getLogger("lucent")


class Store:
    def __init__(self, url=URL):
        self.url, self.queue = url, ThreadPoolExecutor(max_workers=1)

    def _connect(self):
        return psycopg.connect(self.url, connect_timeout=3, row_factory=dict_row)

    def _write(self, sql, values):
        def work():
            try:
                with self._connect() as db:
                    db.execute(sql, values)
            except psycopg.Error as e:
                log.warning("not saved: %s", str(e).splitlines()[0])
        self.queue.submit(work)

    def ready(self):
        try:
            self._connect().close()
            return True
        except psycopg.Error:
            return False

    def start(self, call_id, borrower, overdue, model):
        self._write("insert into call (call_id, borrower_name, overdue, model_version) values (%s, %s, %s, %s)",
                    (call_id, borrower, overdue, model))

    def second(self, call_id, r):
        """One record of lucent/pipeline.py."""
        scores, reading = r.get("scores", {}), r.get("reading", {})
        row = {"call_id": call_id, "t": r["t"], "speech": r["speech"], **{s: scores.get(s) for s in STATES},
               "arousal": r.get("arousal"), "valence": r.get("valence"), "state": reading.get("state"),
               "red_flag": r.get("red_flag") or reading.get("red_flag"), "action": r["action"],
               "tone": r["tone"] and r["tone"]["tone"], "latched": r["latched"], "reason": r.get("reason")}
        self._write(f"insert into call_second ({', '.join(row)}) values ({', '.join(f'%({c})s' for c in row)})", row)

    def line(self, call_id, at_s, speaker, text):
        self._write("insert into transcript_line (call_id, at_s, speaker, text) values (%s, %s, %s, %s)",
                    (call_id, at_s, speaker, text))

    def handed_off(self, call_id, at_s, reason):
        self._write("update call set status = 'human', latched_at_s = %s, latch_reason = %s where call_id = %s",
                    (at_s, reason, call_id))

    def end(self, call_id):
        self._write("update call set ended_at = now(), status = case status when 'ai' then 'ended' else status end "
                    "where call_id = %s", (call_id,))

    def latest(self):
        """The last call and its lines, or None if there is none or the database is stopped."""
        try:
            with self._connect() as db:
                call = db.execute("select call_id, started_at, status, latch_reason from call "
                                  "order by started_at desc limit 1").fetchone()
                return call and {**call, "lines": db.execute(
                    "select at_s, speaker, text from transcript_line where call_id = %s order by line_id",
                    (call["call_id"],)).fetchall()}
        except psycopg.Error as e:
            log.warning("no saved call: %s", str(e).splitlines()[0])
            return None
