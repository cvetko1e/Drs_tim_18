"""Slanje imejla u zasebnom procesu (biblioteka multiprocessing).

HTTP zahtev samo stavi poruku u red i odmah se završava. Poseban proces uzima
poruke iz reda i razgovara sa SMTP serverom. Taj proces ne pristupa bazi ni
Redis-u: dobija gotovu poruku i SMTP podešavanja.
"""

import logging
import multiprocessing
import queue
import signal
import smtplib
import ssl
import threading
from email.message import EmailMessage

from flask import current_app

SMTP_TIMEOUT_SECONDS = 15

# "spawn" se ponaša isto na Windows-u i Linux-u i ne kopira niti Engine-a.
_context = multiprocessing.get_context("spawn")
_lock = threading.Lock()
_queue = None
_process = None


def send_email(to, subject, body):
    """Predaje poruku procesu za slanje. Vraća False ako SMTP nije podešen."""
    settings = current_app.config["SMTP"]
    if not settings["host"]:
        current_app.logger.warning("SMTP_HOST nije podešen, imejl nije poslat")
        return False
    _running_queue(settings).put({"to": to, "subject": subject, "body": body})
    return True


def _running_queue(settings):
    """Pokreće proces pri prvom slanju i ponovo ako je u međuvremenu pao."""
    global _queue, _process
    with _lock:
        if _process is None or not _process.is_alive():
            _queue = _queue or _context.Queue()
            _process = _context.Process(
                target=mail_worker, args=(_queue, settings), name="mail-worker", daemon=True
            )
            _process.start()
        return _queue


def mail_worker(messages, settings):
    """Telo zasebnog procesa."""
    logging.basicConfig(level=logging.INFO, format="[%(processName)s] %(message)s")
    # Ctrl+C obrađuje Engine, koji pri izlasku gasi i ovaj proces.
    signal.signal(signal.SIGINT, signal.SIG_IGN)

    while multiprocessing.parent_process().is_alive():
        try:
            message = messages.get(timeout=5)
        except queue.Empty:
            continue
        try:
            deliver(message, settings)
            logging.info("Imejl '%s' je predat SMTP serveru", message["subject"])
        except (OSError, smtplib.SMTPException) as error:
            # Bez automatskog ponavljanja, da primalac ne dobije istu poruku dva puta.
            logging.error("Imejl '%s' nije poslat: %s", message["subject"], type(error).__name__)


def deliver(message, settings):
    email = EmailMessage()
    email["From"] = settings["sender"]
    email["To"] = message["to"]
    email["Subject"] = message["subject"]
    email.set_content(message["body"])

    with connect(settings) as smtp:
        if settings["security"] == "starttls":
            smtp.starttls(context=ssl.create_default_context())
        if settings["user"]:
            smtp.login(settings["user"], settings["password"])
        smtp.send_message(email)


def connect(settings):
    address = (settings["host"], settings["port"])
    if settings["security"] == "ssl":
        context = ssl.create_default_context()
        return smtplib.SMTP_SSL(*address, timeout=SMTP_TIMEOUT_SECONDS, context=context)
    return smtplib.SMTP(*address, timeout=SMTP_TIMEOUT_SECONDS)
