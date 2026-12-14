"""Saves live calls and tickets to Postgres (the db service in compose.yaml, db/schema.sql). Audio is never saved.
From origin/demo/soumil. Without psycopg installed or the database running, nothing is saved and calls work.

Writes wait in a queue on their own thread, so the database can be slow or stopped without touching a call.
Only a ticket is waited for, because Ava says its number.
"""
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

def _driver():
    """psycopg, or None (saving is then off). Windows Application Control can block the client file bundled
    with psycopg[binary]; the one from an installed PostgreSQL is then used instead."""
    for attempt in (1, 2):
        try:
            import psycopg
            import psycopg.rows
            import psycopg.types.json
            return psycopg
        except ImportError:
            found = sorted(Path(os.environ.get("ProgramFiles", "C:/Program Files")).glob("PostgreSQL/*/bin"))
            if attempt == 2 or sys.platform != "win32" or not found:
                return None
            os.environ["PSYCOPG_IMPL"] = "python"
            os.environ["PATH"] += os.pathsep + str(found[-1])
            for name in [n for n in sys.modules if n.split(".")[0] == "psycopg"]:
                del sys.modules[name]


psycopg = _driver()
dict_row = psycopg.rows.dict_row if psycopg else None
Jsonb = psycopg.types.json.Jsonb if psycopg else None

from lucent.profiles import BORROWERS, Borrower

URL = os.environ.get("DATABASE_URL", "postgresql://lucent:lucent@127.0.0.1:5433/lucent")
BORROWER_SQL = Path(__file__).parent.parent / "db/borrower.sql"
STATES = ("calm", "stressed", "angry", "distressed", "resigned")
log = logging.getLogger("lucent")


class Store:
    def __init__(self, url=URL):
        self.url, self.queue = url, ThreadPoolExecutor(max_workers=1)

    def _connect(self):
        return psycopg.connect(self.url, connect_timeout=3, row_factory=dict_row)

    def _submit(self, work):
        """Runs work(db) in one transaction, after everything already queued. Its result is None if that fails."""
        def safely():
            try:
                with self._connect() as db:
                    return work(db)
            except psycopg.Error as e:
                log.warning("not saved: %s", str(e).splitlines()[0])
        return self.queue.submit(safely)

    def _write(self, sql, values):
        self._submit(lambda db: db.execute(sql, values) and None)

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
        scores, reading = dict(zip(("calm", "angry", "distressed"), r.get("p") or ())), r.get("reading", {})
        row = {"call_id": call_id, "t": r["t"], "speech": r["speech"], **{s: scores.get(s) for s in STATES},
               "arousal": r.get("arousal"), "valence": r.get("valence"), "state": reading.get("state"),
               "red_flag": r.get("red_flag") or reading.get("red_flag"), "action": r.get("action"),
               "tone": None, "latched": bool(r.get("latched")), "reason": r.get("reason")}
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

    def latest(self, borrower=None):
        """The last call, of one borrower if named, with its lines and its ticket, or None if there is none or the
        database is stopped."""
        try:
            with self._connect() as db:
                call = db.execute("select call_id, started_at, status, latch_reason from call "
                                  "where %(name)s::text is null or borrower_name = %(name)s "
                                  "order by started_at desc limit 1", {"name": borrower}).fetchone()
                return call and {**call, "lines": db.execute(
                    "select at_s, speaker, text from transcript_line where call_id = %s order by line_id",
                    (call["call_id"],)).fetchall(), "ticket": db.execute(
                    "select t.*, e.what = 'made' as new from ticket_event e join ticket t using (number) "
                    "where e.call_id = %s order by e.event_id desc limit 1", (call["call_id"],)).fetchone()}
        except psycopg.Error as e:
            log.warning("no saved call: %s", str(e).splitlines()[0])
            return None

    # ---- borrowers ----

    def seed_borrowers(self):
        """Makes the table if it is not there and writes the made-up borrowers. Calls and tickets stay."""
        def work(db):
            db.execute(BORROWER_SQL.read_text())
            db.execute("delete from borrower where not borrower_id = any(%s)", ([b.borrower_id for b in BORROWERS],))
            for b in BORROWERS:
                row = {**asdict(b), "history": Jsonb(b.history)}
                keep = ", ".join(f"{c} = excluded.{c}" for c in row if c != "borrower_id")
                db.execute(f"insert into borrower ({', '.join(row)}) values ({', '.join(f'%({c})s' for c in row)}) "
                           f"on conflict (borrower_id) do update set {keep}", row)
        self._submit(work).result()         # waited for: a call may read it at once

    def borrowers(self):
        """The borrowers as stored, or None if the database is stopped or holds none."""
        try:
            with self._connect() as db:
                return [Borrower(**row) for row in db.execute("select * from borrower order by borrower_id")] or None
        except psycopg.Error as e:
            log.warning("no borrowers read: %s", str(e).splitlines()[0])
            return None

    # ---- tickets ----

    def ticket(self, call_id, borrower, amount, kind, words, state, person, close_by, report=None):
        """Updates the borrower's open ticket of this type, or makes one. Returns it, with "new", or None if it
        could not be saved. Once a ticket needs a person it stays so until it is closed."""
        row = {"borrower_name": borrower, "type": kind, "amount": amount, "words": words, "state": state,
               "status": "needs person" if person else "open", "close_by": close_by.astimezone()}

        def work(db):
            old = db.execute("select number, status from ticket where borrower_name = %(borrower_name)s "
                             "and type = %(type)s and status <> 'closed' and not sample", row).fetchone()
            if old:
                if old["status"] == "needs person":
                    row["status"] = old["status"]
                saved = db.execute("update ticket set words = coalesce(nullif(%(words)s, ''), words), "
                                   "state = %(state)s, status = %(status)s, close_by = %(close_by)s where number = %(number)s returning *",
                                   {**row, "number": old["number"]}).fetchone()
            else:
                saved = self._insert(db, "ticket", row)
            self._insert(db, "ticket_event", {"number": saved["number"], "call_id": call_id, "words": words,
                                              "what": "updated" if old else "made", "close_by": row["close_by"],
                                              "report": Jsonb(report or {})})
            return {**saved, "new": not old}
        return self._submit(work).result()

    def person_ticket(self, borrower):
        """The number of this borrower's open ticket that needs a person, or None."""
        def work(db):
            row = db.execute("select number from ticket where borrower_name = %s and status = 'needs person' "
                             "and not sample limit 1", (borrower,)).fetchone()
            return row and row["number"]
        return self._submit(work).result()

    def close_ticket(self, number):
        """True if it is now closed, False if there is no such ticket, None if it could not be saved."""
        def work(db):
            closed = db.execute("update ticket set status = 'closed' where number = %s and status <> 'closed' "
                                "returning close_by", (number,)).fetchone()
            if closed:
                self._insert(db, "ticket_event", {"number": number, "what": "closed", "close_by": closed["close_by"]})
            return bool(closed or db.execute("select 1 from ticket where number = %s", (number,)).fetchone())
        return self._submit(work).result()

    def tickets(self):
        """Every ticket with its history, the soonest to close first, or None if the database is stopped."""
        def work(db):
            rows = {t["number"]: {**t, "events": []} for t in db.execute("select * from ticket order by close_by")}
            for event in db.execute("select number, call_id, at, what, words, close_by, report, latch_reason as reason "
                                    "from ticket_event left join call using (call_id) order by event_id"):
                rows[event.pop("number")]["events"].append(event)
            return list(rows.values())
        return self._submit(work).result()

    def _insert(self, db, table, row):
        return db.execute(f"insert into {table} ({', '.join(row)}) values ({', '.join(f'%({c})s' for c in row)}) "
                          "returning *", row).fetchone()
