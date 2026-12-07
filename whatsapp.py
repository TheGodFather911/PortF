import hashlib
import hmac
import os
from urllib.parse import urlsplit

import requests
from flask import Blueprint, abort, request
from publishing import LIMIT, publish

webhook = Blueprint("whatsapp", __name__)


@webhook.route("/integrations/whatsapp", methods=["GET","POST"])
def whatsapp():
    phone = os.getenv("WA_PHONE_ID")
    if not phone:
        abort(503)
    if request.method == "GET":
        token = os.getenv("WA_VERIFY_TOKEN")
        if token and request.args.get("hub.mode") == "subscribe" and hmac.compare_digest(token, request.args.get("hub.verify_token","")):
            return request.args.get("hub.challenge","")
        abort(403)
    secret = os.getenv("WA_APP_SECRET")
    if not secret:
        abort(503)
    signature = hmac.new(secret.encode(),request.get_data(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest("sha256="+signature,request.headers.get("X-Hub-Signature-256","")):
        abort(403)
    graph = "https://graph.facebook.com/" + os.environ["WA_GRAPH_VERSION"]
    auth = {"Authorization":"Bearer "+os.environ["WA_TOKEN"]}
    for entry in request.json.get("entry",[]):
        for change in entry.get("changes",[]):
            value = change.get("value",{})
            if value.get("metadata",{}).get("phone_number_id") != phone:
                continue
            for message in value.get("messages",[]):
                sender = message["from"]
                if sender != os.getenv("WHATSAPP_PUBLISHER"):
                    continue
                doc = message.get("document")
                pdf = None
                try:
                    if doc:
                        media = requests.get(f"{graph}/{doc['id']}",headers=auth,timeout=10)
                        media.raise_for_status()
                        info = media.json()
                        url = urlsplit(info["url"])
                        if url.scheme != "https" or url.hostname != "lookaside.fbsbx.com" or int(info["file_size"]) > LIMIT:
                            raise ValueError("Média indisponible ou trop volumineux.")
                        with requests.get(info["url"],headers=auth,stream=True,timeout=15,allow_redirects=False) as response:
                            if response.status_code != 200:
                                abort(502)
                            data = bytearray()
                            for chunk in response.iter_content(65536):
                                data.extend(chunk)
                                if len(data)>LIMIT:
                                    raise ValueError("PDF trop volumineux.")
                            pdf = bytes(data)
                    cmd = doc.get("caption","") if doc else message.get("text",{}).get("body","")
                    reply = publish("whatsapp",sender,message["id"],cmd,pdf)
                except ValueError as exc:
                    reply = str(exc)
                sent = requests.post(f"{graph}/{phone}/messages",headers=auth,json={"messaging_product":"whatsapp","to":sender,"type":"text","text":{"body":reply}},timeout=10)
                sent.raise_for_status()
    return "",204
