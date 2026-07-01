"""Train Dijon -> ville de départ du vol. On ne scrape PAS le prix (sites anti-robots) :
on fournit une estimation réaliste + un lien pré-rempli aux bonnes dates, à ouvrir dans un vrai navigateur pour voir/réserver le prix exact en 1 clic.
"""
import villes


def _trainline_link(gare_dest, out_date, ret_date, nb_voyageurs):
    pax = "".join("&passengers[]=1985-01-01" for _ in range(max(1, nb_voyageurs)))
    return (
        "https://www.thetrainline.com/book/results"
        f"?origin={villes.DIJON_GARE}&destination={gare_dest}"
        f"&outwardDate={out_date}T07:00:00&outwardDateType=departAfter"
        f"&inwardDate={ret_date}T17:00:00&inwardDateType=departAfter"
        f"&journeySearchType=return{pax}&directSearch=false"
    )


def build_train_info(ville_nom, origin_airport, out_date, ret_date, cfg):
    """Infos train Dijon -> ville. out_date/ret_date = dates du VOL."""
    v = villes.get(ville_nom)
    nb = cfg["recherche"].get("nb_voyageurs", 2)
    pmax = cfg["recherche"]["prix_max_train_eur"]
    tmin, tmax = v["train_min"], v["train_max"]
    lien = _trainline_link(v["gare"], out_date, ret_date, nb)

    long_trajet = (not v["direct"]) or tmax > pmax
    nav = villes.NAVETTE.get(origin_airport)  # (label, cout_ar, description) ou None

    note = (f"Dijon → {ville_nom} : ~{tmin}–{tmax} €/pers. (train {v['duree']}"
            + ("" if v["direct"] else ", changement") + "). "
            "Prix exact au clic, réserver tôt.")
    return {
        "ville": ville_nom,
        "estimation_min": tmin,
        "estimation_max": tmax,
        "duree": v["duree"],
        "direct": v["direct"],
        "long_trajet": long_trajet,
        "depasse_budget": tmax > pmax,
        "lien_reservation": lien,
        "navette": nav,
        "note": note,
    }
