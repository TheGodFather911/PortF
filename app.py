import os
from flask import Flask, Response, abort, redirect, render_template, request
from publishing import database, migrate

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
migrate()


@app.after_request
def headers(response):
    response.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy":"same-origin"})
    return response


@app.get("/")
def index():
    return redirect("/fr/")


@app.get("/<lang>/")
def home(lang):
    if lang not in ("fr","ar"):
        abort(404)
    category = request.args.get("category","")
    with database() as db:
        categories = db.execute("SELECT * FROM categories ORDER BY rowid").fetchall()
        items = db.execute("SELECT * FROM items WHERE published=1 AND kind='resource' AND (?='' OR category=?) ORDER BY id DESC",(category,category)).fetchall()
        news = db.execute("SELECT * FROM items WHERE published=1 AND kind='announcement' ORDER BY id DESC").fetchall()
    return render_template("home.html", lang=lang, ar=lang=="ar", categories=categories, items=items, news=news, category=category, bio=os.getenv("BIO_"+lang.upper()), name=os.getenv("PROFESSOR_"+lang.upper()))


@app.get("/files/<int:item>")
def download(item):
    with database() as db:
        row = db.execute("SELECT pdf FROM revisions JOIN items ON items.id=revisions.item WHERE item=? AND published=1 ORDER BY revisions.id DESC LIMIT 1",(item,)).fetchone()
    if not row:
        abort(404)
    return Response(row[0], mimetype="application/pdf", headers={"Content-Disposition":f'attachment; filename="resource-{item}.pdf"'})


from whatsapp import webhook
app.register_blueprint(webhook)


@app.post("/api/publish")
def publishing_api():
    import hmac
    from publishing import LIMIT, publish
    token = os.getenv("API_TOKEN")
    if not token or not hmac.compare_digest(request.headers.get("Authorization","").encode(),("Bearer "+token).encode()):
        abort(403)
    request.max_content_length = LIMIT + 65536
    document = request.files.get("pdf")
    try:
        result = publish("api", "service", request.headers.get("Idempotency-Key",""),
                         request.form.get("command",""), document.read(LIMIT+1) if document else None)
    except ValueError as exc:
        return {"error":str(exc)},400
    except PermissionError:
        abort(403)
    return {"reply":result}
