import argparse
import os
import re
import smtplib
import ssl
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .brief import Item, brief
from .feeds import collect


def config(path):
    obj = yaml.safe_load(path.read_text())
    if (
        not isinstance(obj, dict)
        or not re.fullmatch(r"[\w -]{2,100}", obj.get("query", ""))
        or not obj.get("topic")
        or not obj.get("clusters")
    ):
        raise ValueError(
            "Configure a topic, a short plain-text query and named keyword clusters."
        )
    if not obj.get("sources") or set(obj["sources"]) - {"arxiv", "openalex", "nasa"}:
        raise ValueError("Choose only supported public sources.")
    if not all(
        isinstance(v, list) and v and all(isinstance(s, str) and s.strip() for s in v)
        for v in obj["clusters"].values()
    ):
        raise ValueError("Each cluster needs keyword strings.")
    return obj


def send(md):
    need = ["SMTP_HOST", "BRIEF_FROM", "BRIEF_TO"]
    if not all(os.getenv(k) for k in need):
        raise ValueError(
            "Configure SMTP_HOST, BRIEF_FROM and BRIEF_TO before requesting email."
        )
    msg = EmailMessage()
    msg["From"] = os.environ["BRIEF_FROM"]
    msg["To"] = os.environ["BRIEF_TO"]
    msg["Subject"] = md.splitlines()[0].removeprefix("# ")
    msg.set_content(md)
    with smtplib.SMTP_SSL(
        os.environ["SMTP_HOST"], 465, timeout=20, context=ssl.create_default_context()
    ) as server:
        if os.getenv("SMTP_USER"):
            server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(msg)


def main():
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, default=Path("config/topic.yml"))
    p.add_argument("--out", type=Path, default=Path(".work"))
    p.add_argument("--end", type=date.fromisoformat, default=date.today())
    p.add_argument("--example", action="store_true")
    p.add_argument("--email", action="store_true")
    args = p.parse_args()
    try:
        cfg = config(args.config)
        end = args.end
        if args.example:
            items = [
                Item(
                    title,
                    "https://example.org/" + str(i),
                    end - timedelta(days=age),
                    "Synthetic example",
                )
                for i, (title, age) in enumerate(
                    [
                        ("Grid storage dispatch baseline", 9),
                        ("Grid storage battery baseline", 8),
                        ("Sodium batteries for grid storage", 2),
                        ("Second sodium battery comparison", 1),
                        ("Forecasting grid dispatch", 0),
                        ("Grid storage tariff comparison", 0),
                    ]
                )
            ]
        else:
            items = [
                item
                for source in cfg["sources"]
                for item in collect(source, cfg["query"], end, args.out)
            ]
        md, html = brief(cfg, items, end)
        if args.example:
            md = "Synthetic example; not a current research report.\n\n" + md
            html = html.replace(
                "<main>",
                "<main><p>Synthetic example; not a current research report.</p>",
            )
        args.out.mkdir(exist_ok=True, parents=True)
        prefix = ("example-" if args.example else "") + end.isoformat()
        for ext, body in [("md", md), ("html", html)]:
            (args.out / (prefix + "." + ext)).write_text(body, encoding="utf-8")
        print(md)
        if args.email:
            send(md)
    except (OSError, ValueError, yaml.YAMLError, smtplib.SMTPException) as exc:
        p.exit(2, f"signal-scout: {exc}\n")
