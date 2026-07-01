"""Envoi d'email via Gmail (SMTP + mot de passe d'application).
En mode_test=true, l'email part vers 'destinataire_test' au lieu du destinataire réel."""
import smtplib, ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def destinataire(cfg):
    e = cfg["email"]
    return e["destinataire_test"] if e.get("mode_test", True) else e["destinataire_reel"]


def send_email(cfg, sujet, html, texte):
    e = cfg["email"]
    exp = e["expediteur_gmail"]
    mdp = e["mot_de_passe_application"]
    dest = destinataire(cfg)

    if not mdp or "REMPLIR" in mdp:
        raise RuntimeError("Mot de passe d'application Gmail non configuré (config.json).")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = sujet
    msg["From"] = f"Veille Vols Lisbonne <{exp}>"
    msg["To"] = dest
    msg.attach(MIMEText(texte, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx) as s:
        s.login(exp, mdp)
        s.sendmail(exp, [dest], msg.as_string())
    return dest
