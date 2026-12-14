"""Saves live calls and tickets to Postgres (compose.yaml, db/schema.sql). Audio is never saved.

Writes wait in a queue on their own thread, so the database can be slow or stopped without touching a call.
Only a ticket is waited for, because Ava says its number.
"""
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

try:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb
except ImportError as e:      # Windows can block its DLL: calls then run as with the database stopped, nothing saved
    logging.getLogger("lucent").warning("no database driver, nothing is saved: %s", str(e).splitlines()[0])

    class psycopg:            # noqa: N801 - stands in for the module
        class Error(Exception):
            pass

        @staticmethod
        def connect(*args, **kwargs):
            raise psycopg.Error("the database driver could not be loaded")

    dict_row, Jsonb = None, lambda value: value

from lucent.profiles import BORROWERS, Borrower
from lucent.tickets import samples

URL = os.environ.get("DATABASE_URL", "postgresql://lucent:lucent@127.0.0.1:5434/lucent")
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
                    "select t.*, e.what = 'made' as new, e.report from ticket_event e join ticket t using (number) "
                    "where e.call_id = %s order by e.event_id desc limit 1", (call["call_id"],)).fetchone()}
        except psycopg.Error as e:
            log.warning("no saved call: %s", str(e).splitlines()[0])
            return None

    # ---- borrowers ----

    def seed_borrowers(self):
        """Makes the table if it is not there and writes the made-up borrowers. Calls and tickets stay."""
        def work(db):
            db.execute(BORROWER_SQL.read_text())
            db.execute("alter table ticket_event add column if not exists report jsonb")   # databases made before 14 Dec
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

    def agreed_ticket(self, borrower):
        """The open ticket this borrower agreed to last, or None."""
        return self._submit(lambda db: db.execute(
            "select t.* from ticket t join ticket_event using (number) where borrower_name = %s and not sample "
            "and status <> 'closed' and type not in ('no_outcome', 'handed_off') order by event_id desc limit 1",
            (borrower,)).fetchone()).result()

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

    def sample_tickets(self):
        """Puts the made-up tickets back, with dates around today. Real ones are not touched."""
        def work(db):
            db.execute("delete from ticket where sample")
            for t in samples(datetime.now()):
                made, closed = t.pop("made").astimezone(), t["status"] == "closed"
                t["close_by"] = t["close_by"].astimezone()
                self._insert(db, "ticket", {**t, "sample": True})
                event = {"number": t["number"], "at": made, "close_by": t["close_by"]}
                self._insert(db, "ticket_event", {**event, "what": "made", "words": t["words"]})
                if closed:
                    self._insert(db, "ticket_event", {**event, "what": "closed", "at": t["close_by"]})
        self._submit(work)

    def _insert(self, db, table, row):
        return db.execute(f"insert into {table} ({', '.join(row)}) values ({', '.join(f'%({c})s' for c in row)}) "
                          "returning *", row).fetchone()
