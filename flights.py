"""Recherche de vols A/R Paris <-> Lisbonne sous un prix plafond, sur une fenêtre de
dates, pour un séjour de N à M nuits.

Deux sources :
  - Ryanair (gratuit, sans clé) : couvre Beauvais. Toujours actif.
  - Agrégateur Travelpayouts/Aviasales (toutes compagnies) : actif si un 'token' est
    présent dans la config. Couvre CDG / Orly / Beauvais et toutes les compagnies.

Chaque résultat est un dict normalisé :
  {origin, destination, out_date, ret_date, nuits, prix_eur, compagnie, source, lien}
"""
from datetime import date, datetime, timedelta
import requests

import villes

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Veille-Vols/1.0"


def _d(s):
    """Parse une date 'YYYY-MM-DD' (éventuellement avec heure) en objet date."""
    return datetime.fromisoformat(s[:19]).date() if s else None


# --------------------------------------------------------------------------- #
# Source 1 : Ryanair (gratuit, sans clé)
# --------------------------------------------------------------------------- #
def search_ryanair(origin, dest, date_from, date_to, stay_min, stay_max, max_price):
    url = "https://services-api.ryanair.com/farfnd/v4/roundTripFares"
    params = {
        "departureAirportIataCode": origin,
        "arrivalAirportIataCode": dest,
        "outboundDepartureDateFrom": date_from.isoformat(),
        "outboundDepartureDateTo": date_to.isoformat(),
        "inboundDepartureDateFrom": (date_from + timedelta(days=stay_min)).isoformat(),
        "inboundDepartureDateTo": (date_to + timedelta(days=stay_max)).isoformat(),
        "durationFrom": stay_min,
        "durationTo": stay_max,
        "currency": "EUR",
        "priceValueTo": max_price,
    }
    out = []
    try:
        r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=30)
        r.raise_for_status()
        for f in r.json().get("fares", []):
            ob, ib = f.get("outbound", {}), f.get("inbound", {})
            od, rd = _d(ob.get("departureDate")), _d(ib.get("departureDate"))
            if not od or not rd:
                continue
            nuits = (rd - od).days
            if not (stay_min <= nuits <= stay_max):
                continue
            price = f.get("summary", {}).get("price", {}).get("value")
            if price is None or price > max_price:
                continue
            out.append({
                "origin": ob.get("departureAirport", {}).get("iataCode", origin),
                "destination": dest,
                "out_date": od.isoformat(),
                "ret_date": rd.isoformat(),
                "nuits": nuits,
                "prix_eur": round(float(price), 2),
                "compagnie": "Ryanair",
                "source": "ryanair",
                "lien": "https://www.ryanair.com/fr/fr/trip/flights/select"
                        f"?adults=1&dateOut={od.isoformat()}&dateIn={rd.isoformat()}"
                        f"&originIata={origin}&destinationIata={dest}&isReturn=true",
            })
    except Exception as e:
        print(f"  [ryanair {origin}->{dest}] erreur: {type(e).__name__}: {e}")
    return out


# --------------------------------------------------------------------------- #
# Source 2 : Travelpayouts / Aviasales (toutes compagnies, clé gratuite)
# --------------------------------------------------------------------------- #
def search_aggregator(origin_city, dest_city, date_from, date_to,
                      stay_min, stay_max, max_price, token, marker=""):
    """Interroge les mois couverts par la fenêtre, récupère les A/R les moins chers
    toutes compagnies, puis filtre par durée de séjour et prix."""
    if not token:
        return []
    out, seen = [], set()
    months, cur = [], date_from.replace(day=1)
    while cur <= date_to:
        months.append(cur.strftime("%Y-%m"))
        cur = (cur + timedelta(days=32)).replace(day=1)
    for m in months:
        try:
            r = requests.get(
                "https://api.travelpayouts.com/aviasales/v3/prices_for_dates",
                params={
                    "origin": origin_city, "destination": dest_city,
                    "departure_at": m, "return_at": m,
                    "one_way": "false", "direct": "true", "unique": "false",
                    "sorting": "price", "currency": "eur", "limit": 100,
                    "token": token, "market": "fr",
                },
                headers={"User-Agent": UA}, timeout=30)
            r.raise_for_status()
            for t in r.json().get("data", []):
                if t.get("transfers") not in (0, None):  # vols directs seulement
                    continue
                od, rd = _d(t.get("departure_at")), _d(t.get("return_at"))
                if not od or not rd:
                    continue
                if not (date_from <= od <= date_to):
                    continue
                nuits = (rd - od).days
                if not (stay_min <= nuits <= stay_max):
                    continue
                price = t.get("price")
                if price is None or price > max_price:
                    continue
                key = (od, rd, round(float(price)))
                if key in seen:
                    continue
                seen.add(key)
                origin_code = t.get("origin_airport") or t.get("origin", origin_city)
                link = t.get("link", "")
                if link.startswith("/"):
                    link = "https://www.aviasales.com" + link
                    if marker:
                        link += ("&" if "?" in link else "?") + f"marker={marker}"
                out.append({
                    "origin": origin_code,
                    "destination": t.get("destination", dest_city),
                    "out_date": od.isoformat(),
                    "ret_date": rd.isoformat(),
                    "nuits": nuits,
                    "prix_eur": round(float(price), 2),
                    "compagnie": t.get("airline", "?"),
                    "source": "aggregateur",
                    "lien": link,
                })
        except Exception as e:
            print(f"  [aggregateur {origin_city}->{dest_city} {m}] erreur: {type(e).__name__}: {e}")
    return out


# --------------------------------------------------------------------------- #
# Orchestration des deux sources
# --------------------------------------------------------------------------- #
def _total_estime(d):
    """Coût total estimé/personne = vol + milieu de fourchette train + navette
    éventuelle. Sert à classer les bons plans par budget réel, pas juste le vol."""
    v = villes.get(d.get("ville", "")) or {}
    train_mid = (v.get("train_min", 60) + v.get("train_max", 100)) / 2
    navette = villes.NAVETTE.get(d["origin"], (None, 0, ""))[1]
    return d["prix_eur"] + train_mid + navette


def find_flight_deals(cfg):
    r = cfg["recherche"]
    today = date.today()
    date_from = today + timedelta(days=2)
    date_to = today + timedelta(days=r["fenetre_recherche_jours"])
    smin, smax = r["sejour_min_jours"], r["sejour_max_jours"]
    maxp = r["prix_max_vol_eur"]
    dest = r["destination"]
    token = cfg.get("aggregateur", {}).get("token", "")
    marker = cfg.get("aggregateur", {}).get("marker", "")

    deals = []
    for v in villes.VILLES:
        ville_deals = []
        # Ryanair (prix frais) pour les aéroports desservis
        for ap in v["ryanair"]:
            ville_deals += search_ryanair(ap, dest, date_from, date_to, smin, smax, maxp)
        # Agrégateur (toutes compagnies) sur le code IATA de la ville
        ville_deals += search_aggregator(v["iata"], dest, date_from, date_to,
                                         smin, smax, maxp, token, marker)
        for d in ville_deals:
            d["ville"] = v["nom"]
        deals += ville_deals

    # Dédoublonnage : moins cher par (ville, date aller, date retour)
    best = {}
    for d in deals:
        k = (d["ville"], d["out_date"], d["ret_date"])
        if k not in best or d["prix_eur"] < best[k]["prix_eur"]:
            best[k] = d
    # Classement par budget TOTAL estimé (vol + train + navette)
    return sorted(best.values(), key=_total_estime)
