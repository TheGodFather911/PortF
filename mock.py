"""Local publisher simulator. Uses the same command service as both providers."""
import argparse
from pathlib import Path
from publishing import LIMIT, migrate, publish

parser = argparse.ArgumentParser()
parser.add_argument("channel",choices=["whatsapp","discord"])
parser.add_argument("sender")
parser.add_argument("event")
parser.add_argument("command")
parser.add_argument("--pdf",type=Path)
args = parser.parse_args()
migrate()
data = None
if args.pdf:
    with args.pdf.open("rb") as stream:
        data = stream.read(LIMIT+1)
print(publish(args.channel,args.sender,args.event,args.command,data))
