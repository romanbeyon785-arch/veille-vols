"""Villes de départ en France, avec leur lien vol (code IATA) et leur lien train
depuis Dijon (code gare Trainline) + estimation du train A/R par personne.

train_min / train_max : fourchette réaliste A/R par personne, réservé à l'avance.
direct=False => changement (souvent à Paris) => trajet plus long et plus cher.
"""

DIJON_GARE = "urn:trainline:generic:loc:1782"

VILLES = [
    # nom,        IATA, aéroports Ryanair,   gare Trainline,                         train_min, train_max, durée,   direct
    {"nom": "Paris",       "iata": "PAR", "ryanair": ["BVA", "CDG", "ORY"],
     "gare": "urn:trainline:generic:loc:4916", "train_min": 50, "train_max": 90,  "duree": "1h35", "direct": True},
    {"nom": "Lyon",        "iata": "LYS", "ryanair": ["LYS"],
     "gare": "urn:trainline:generic:loc:4718", "train_min": 25, "train_max": 55,  "duree": "1h40", "direct": True},
    {"nom": "Marseille",   "iata": "MRS", "ryanair": ["MRS"],
     "gare": "urn:trainline:generic:loc:4791", "train_min": 55, "train_max": 110, "duree": "3h15", "direct": True},
    {"nom": "Strasbourg",  "iata": "SXB", "ryanair": ["SXB"],
     "gare": "urn:trainline:generic:loc:153",  "train_min": 35, "train_max": 70,  "duree": "2h00", "direct": True},
    {"nom": "Mulhouse-Bâle", "iata": "BSL", "ryanair": ["BSL"],
     "gare": "urn:trainline:generic:loc:158",  "train_min": 30, "train_max": 60,  "duree": "1h30", "direct": True},
    {"nom": "Montpellier", "iata": "MPL", "ryanair": ["MPL"],
     "gare": "urn:trainline:generic:loc:22598", "train_min": 65, "train_max": 120, "duree": "3h40", "direct": True},
    {"nom": "Lille",       "iata": "LIL", "ryanair": ["LIL"],
     "gare": "urn:trainline:generic:loc:4652", "train_min": 80, "train_max": 140, "duree": "3h30", "direct": False},
    {"nom": "Nantes",      "iata": "NTE", "ryanair": ["NTE"],
     "gare": "urn:trainline:generic:loc:4866", "train_min": 90, "train_max": 160, "duree": "4h15", "direct": False},
    {"nom": "Nice",        "iata": "NCE", "ryanair": ["NCE"],
     "gare": "urn:trainline:generic:loc:4836", "train_min": 90, "train_max": 160, "duree": "5h45", "direct": False},
    {"nom": "Bordeaux",    "iata": "BOD", "ryanair": ["BOD"],
     "gare": "urn:trainline:generic:loc:827",  "train_min": 100, "train_max": 175, "duree": "5h00", "direct": False},
    {"nom": "Toulouse",    "iata": "TLS", "ryanair": ["TLS"],
     "gare": "urn:trainline:generic:loc:5311", "train_min": 100, "train_max": 180, "duree": "5h30", "direct": False},
]

PAR_NOM = {v["iata"]: v["nom"] for v in VILLES}
PAR_AEROPORT_VILLE = {}
for v in VILLES:
    for a in v["ryanair"]:
        PAR_AEROPORT_VILLE[a] = v["nom"]
    PAR_AEROPORT_VILLE[v["iata"]] = v["nom"]

# Navette aéroport éloigné de la ville-gare (coût A/R par personne approximatif)
NAVETTE = {"BVA": ("Paris-Beauvais", 35, "~1h15 au nord de Paris, navette ~17 €/trajet")}


def get(nom):
    for v in VILLES:
        if v["nom"] == nom:
            return v
    return None


def ville_pour_aeroport(code):
    return PAR_AEROPORT_VILLE.get(code)
