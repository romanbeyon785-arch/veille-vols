"""Agent de veille : cherche les A/R Paris<->Lisbonne sous le plafond, ajoute l'info
train Dijon<->Paris, n'alerte que sur les NOUVEAUX bons plans, par email.

Usage :
  python watcher.py            # passage normal (envoie si bons plans + email configuré)
  python watcher.py --dry-run  # cherche et prépare l'email mais N'ENVOIE PAS (aperçu)
  python watcher.py --sample   # injecte un faux bon plan pour tester le format d'email
"""
import json, sys, os
from datetime import datetime, date

import flights
import trains
import emailer

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(BASE, "config.json")
STATE = os.path.join(BASE, "data", "state.json")
LOG = os.path.join(BASE, "logs", "runs.log")
PREVIEW = os.path.join(BASE, "logs", "preview.html")

AEROPORTS = {"BVA": "Paris-Beauvais", "ORY": "Paris-Orly", "CDG": "Paris-CDG",
             "PAR": "Paris", "LYS": "Lyon", "MRS": "Marseille", "NTE": "Nantes",
             "TLS": "Toulouse", "BOD": "Bordeaux", "NCE": "Nice", "SXB": "Strasbourg",
             "BSL": "Bâle-Mulhouse", "LIL": "Lille", "MPL": "Montpellier", "LIS": "Lisbonne"}
MOIS = ["", "janv.", "févr.", "mars", "avril", "mai", "juin", "juil.", "août",
        "sept.", "oct.", "nov.", "déc."]


def log(msg):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def jolie_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MOIS[d.month]} {d.year}"


def deal_key(d):
    return f"{d.get('ville', '')}|{d['origin']}|{d['out_date']}|{d['ret_date']}"


# --------------------------------------------------------------------------- #
# Construction de l'email
# --------------------------------------------------------------------------- #
def bloc_html(d, cfg):
    t = trains.build_train_info(d["ville"], d["origin"], d["out_date"], d["ret_date"], cfg)
    ap = AEROPORTS.get(d["origin"], d["origin"])
    nav_cout = 0
    navette = ""
    if t["navette"]:
        label, nav_cout, desc = t["navette"]
        navette = (f"<div style='color:#a15c00;font-size:13px;margin-top:4px'>"
                   f"✈️ {label} : {desc} (~{nav_cout} €/pers. A/R en plus).</div>")
    alerte = ""
    if t["long_trajet"]:
        raisons = []
        if not t["direct"]:
            raisons.append("train avec changement")
        if t["depasse_budget"]:
            raisons.append(f"train possiblement > {cfg['recherche']['prix_max_train_eur']} €")
        alerte = (f"<div style='background:#fff3cd;color:#7a5b00;font-size:13px;"
                  f"padding:6px 10px;border-radius:6px;margin-top:8px'>⚠️ "
                  f"{', '.join(raisons)} ({t['duree']} depuis Dijon).</div>")
    total_min = d["prix_eur"] + t["estimation_min"] + nav_cout
    total_max = d["prix_eur"] + t["estimation_max"] + nav_cout
    return f"""
    <div style="border:1px solid #e3e3e3;border-radius:12px;padding:18px;margin:14px 0;font-family:Arial,sans-serif">
      <div style="font-size:13px;color:#2b6cb0;font-weight:bold;text-transform:uppercase;letter-spacing:.5px">Départ {d['ville']}</div>
      <div style="font-size:20px;font-weight:bold;color:#0b6;margin-top:4px">{d['prix_eur']:.0f} € <span style="font-size:14px;color:#555;font-weight:normal">le vol A/R · {d['compagnie']}</span></div>
      <div style="margin-top:8px;font-size:15px">
        🛫 <b>{jolie_date(d['out_date'])}</b> → 🛬 <b>{jolie_date(d['ret_date'])}</b>
        <span style="color:#777">({d['nuits']} nuits · {ap} ↔ Lisbonne)</span>
      </div>
      {navette}
      <div style="margin-top:10px;font-size:14px;color:#333">
        🚆 <b>Train</b> : {t['note']}
      </div>
      {alerte}
      <div style="margin-top:6px;font-size:13px;color:#555">
        💶 Budget estimé/personne : <b>~{total_min:.0f}–{total_max:.0f} €</b> (vol {d['prix_eur']:.0f} € + train ~{t['estimation_min']}–{t['estimation_max']} €{f' + navette ~{nav_cout} €' if nav_cout else ''})
      </div>
      <div style="margin-top:14px">
        <a href="{d['lien']}" style="background:#0b6;color:#fff;text-decoration:none;padding:9px 14px;border-radius:8px;font-size:14px;display:inline-block;margin-right:8px">Voir / réserver le vol</a>
        <a href="{t['lien_reservation']}" style="background:#2b6cb0;color:#fff;text-decoration:none;padding:9px 14px;border-radius:8px;font-size:14px;display:inline-block">Voir le train (Trainline)</a>
      </div>
    </div>"""


def construire_email(deals, cfg):
    n = len(deals)
    titre = (f"🇵🇹 {n} vol{'s' if n > 1 else ''} pas cher pour Lisbonne "
             f"(dès {min(d['prix_eur'] for d in deals):.0f} € A/R)")
    blocs = "".join(bloc_html(d, cfg) for d in deals)
    html = f"""<html><body style="background:#f6f6f6;padding:16px">
      <div style="max-width:600px;margin:auto">
        <h2 style="font-family:Arial,sans-serif;color:#222">🇵🇹 Bons plans Lisbonne depuis la France</h2>
        <p style="font-family:Arial,sans-serif;color:#555;font-size:14px">
          Vol aller-retour sous {cfg['recherche']['prix_max_vol_eur']} €, séjour de
          {cfg['recherche']['sejour_min_jours']} à {cfg['recherche']['sejour_max_jours']} nuits,
          au départ de plusieurs villes. Classés par budget total le plus bas (vol + train depuis Dijon).
          Le prix du train se confirme au clic.
        </p>
        {blocs}
        <p style="font-family:Arial,sans-serif;color:#999;font-size:12px;margin-top:20px">
          Les prix bougent vite — réservez vite si ça vous plaît. Recherche automatique quotidienne.
        </p>
      </div></body></html>"""
    lignes = [f"- [{d['ville']}] {d['prix_eur']:.0f} € A/R ({d['compagnie']}) : "
              f"{jolie_date(d['out_date'])} -> {jolie_date(d['ret_date'])}, {d['nuits']} nuits\n"
              f"  Vol : {d['lien']}" for d in deals]
    texte = "Bons plans Lisbonne depuis Paris\n\n" + "\n".join(lignes)
    return titre, html, texte


# --------------------------------------------------------------------------- #
# Passage principal
# --------------------------------------------------------------------------- #
def run(dry_run=False, sample=False):
    cfg = load_json(CONFIG, None)
    if cfg is None:
        log("ERREUR: config.json absent. Copie config.example.json -> config.json.")
        return 1

    if sample:
        deals = [{"ville": "Paris", "origin": "BVA", "destination": "LIS",
                  "out_date": "2026-10-12", "ret_date": "2026-10-15", "nuits": 3,
                  "prix_eur": 80.98, "compagnie": "Ryanair", "source": "ryanair",
                  "lien": "https://www.ryanair.com/"},
                 {"ville": "Marseille", "origin": "MRS", "destination": "LIS",
                  "out_date": "2026-09-19", "ret_date": "2026-09-24", "nuits": 5,
                  "prix_eur": 67.0, "compagnie": "Ryanair", "source": "aggregateur",
                  "lien": "https://www.aviasales.com/"}]
        log("Mode --sample : 1 faux bon plan injecté.")
    else:
        log("Recherche des vols en cours...")
        deals = flights.find_flight_deals(cfg)
        log(f"{len(deals)} vol(s) sous {cfg['recherche']['prix_max_vol_eur']} € trouvés.")

    if not deals:
        log("Aucun bon plan. Pas d'email.")
        return 0

    # Filtrage des nouveautés (anti-doublon / re-alerte si baisse >= 10 €)
    state = load_json(STATE, {})
    nouveaux = []
    for d in deals:
        k = deal_key(d)
        ancien = state.get(k)
        if ancien is None or d["prix_eur"] <= ancien - 10:
            nouveaux.append(d)

    if not nouveaux:
        log(f"{len(deals)} bon(s) plan mais déjà signalés. Pas d'email.")
        return 0

    titre, html, texte = construire_email(nouveaux, cfg)

    mdp = cfg["email"].get("mot_de_passe_application", "")
    email_pret = mdp and "REMPLIR" not in mdp
    if dry_run or not email_pret:
        with open(PREVIEW, "w", encoding="utf-8") as f:
            f.write(html)
        raison = "dry-run" if dry_run else "email non configuré"
        log(f"APERÇU généré ({raison}) : {len(nouveaux)} bon(s) plan -> {PREVIEW}. "
            f"(state NON modifié)")
        return 0

    dest = emailer.send_email(cfg, titre, html, texte)
    log(f"EMAIL envoyé à {dest} : {len(nouveaux)} bon(s) plan.")
    # On mémorise seulement après envoi réussi
    for d in nouveaux:
        state[deal_key(d)] = d["prix_eur"]
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    sys.exit(run(dry_run="--dry-run" in args, sample="--sample" in args))
