import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
LIMIT = 8 * 1024 * 1024


@contextmanager
def database():
    path = Path(os.environ.get("PORTF_DB", ROOT / "instance/library.db"))
    path.parent.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(path, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        with db:
            yield db
    finally:
        db.close()


def migrate():
    with database() as db:
        db.executescript((ROOT / "migrations/001.sql").read_text())


def publish(channel, sender, event, command, pdf=None):
    allowed = os.environ.get(channel.upper() + "_PUBLISHER")
    if not allowed or sender != allowed:
        raise PermissionError("Accès refusé.")
    if not event or len(command) > 4000:
        raise ValueError("Commande invalide.")
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        seen = db.execute("SELECT reply FROM events WHERE channel=? AND event=?", (channel, event)).fetchone()
        if seen:
            return seen[0]
        fields = [part.strip() for part in command.split("|")]
        if any(not part for part in fields):
            raise ValueError("Champ vide.")
        action, *args = fields
        if action in ("draft", "replace"):
            if not pdf or len(pdf) > LIMIT or not pdf.startswith(b"%PDF-") or b"%%EOF" not in pdf[-1024:]:
                raise ValueError("PDF requis (8 Mio maximum).")
        if action == "draft" and len(args) == 3:
            category, fr, ar = args
            if not db.execute("SELECT 1 FROM categories WHERE id=?", (category,)).fetchone():
                raise ValueError("Catégorie inconnue.")
            item = db.execute("INSERT INTO items(kind,category,fr,ar) VALUES('resource',?,?,?)", args).lastrowid
            db.execute("INSERT INTO revisions(item,pdf) VALUES(?,?)", (item,pdf))
            reply = f"Brouillon #{item} · {fr} / {ar}. Confirmer avec confirm|{item}"
        elif action == "announce" and len(args) == 2:
            item = db.execute("INSERT INTO items(kind,fr,ar) VALUES('announcement',?,?)", args).lastrowid
            reply = f"Annonce #{item}. Confirmer avec confirm|{item}"
        elif args and args[0].isdigit():
            item = int(args[0])
            record = db.execute("SELECT kind FROM items WHERE id=?", (item,)).fetchone()
            if not record:
                raise ValueError("Publication introuvable.")
            if action in ("confirm","unpublish") and len(args) == 1:
                db.execute("UPDATE items SET published=? WHERE id=?", (action == "confirm",item))
            elif action == "edit" and len(args) == 3:
                db.execute("UPDATE items SET fr=?,ar=? WHERE id=?", (*args[1:],item))
            elif action == "replace" and len(args) == 1 and record[0] == "resource":
                db.execute("INSERT INTO revisions(item,pdf) VALUES(?,?)", (item,pdf))
            else:
                raise ValueError("Commande invalide.")
            reply = f"OK · {action} #{item}"
        else:
            raise ValueError("Utiliser draft|catégorie|français|arabe ou announce|français|arabe.")
        db.execute("INSERT INTO events VALUES(?,?,?)", (channel,event,reply))
        return reply
