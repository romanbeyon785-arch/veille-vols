# ✈️ Veille vols — l'agent qui guette les billets pas chers pour faire venir tes proches

Un petit agent qui cherche **chaque jour** un aller-retour **France → Lisbonne sous 100 €** au départ de 11 villes (Paris, Lyon, Marseille, Strasbourg, Bâle-Mulhouse, Montpellier, Lille, Nantes, Nice, Bordeaux, Toulouse), ajoute le **prix du train** jusqu'à la ville de départ pour donner le **vrai budget total**, et **envoie un email** seulement quand un **nouveau** bon plan apparaît.

Je l'ai construit pour faire venir mes parents plus souvent — sans écrire une ligne de code, en pilotant une IA en français. Ce dépôt est la version que tout le monde peut installer et adapter.

## Comment ça marche

1. Chaque jour, pour chaque ville de départ, l'agent interroge **Ryanair** (gratuit, sans clé) et, en option, un **agrégateur toutes compagnies** (Travelpayouts — token gratuit).
2. Il garde les **vols directs**, **A/R sous le plafond**, **séjour 3-7 nuits**.
3. Il ajoute le **train** depuis ta ville (estimation réaliste + **lien pré-rempli** aux bonnes dates — les sites de train bloquent les robots, le prix exact se voit en 1 clic).
4. Il classe par **budget total** (vol + train) et envoie un email récapitulatif — uniquement pour les **nouveaux** bons plans, donc pas de spam.

## Installation en parlant à une IA (recommandé si tu ne codes pas)

Ouvre [Claude Code](https://claude.com/claude-code) dans un dossier vide et colle ceci :

> Clone https://github.com/romanbeyon785-arch/veille-vols, installe ses dépendances dans un environnement virtuel, aide-moi à remplir config.json à partir de config.example.json (je te donnerai mon Gmail et je créerai un mot de passe d'application), fais un test avec `python watcher.py --dry-run`, puis installe le lancement automatique quotidien à 8h sur mon Mac.

L'IA s'occupe de tout, y compris du planificateur. C'est exactement comme ça que ce projet a été construit.

## Installation classique

```bash
git clone https://github.com/romanbeyon785-arch/veille-vols
cd veille-vols
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
cp config.example.json config.json   # puis édite config.json
./.venv/bin/python watcher.py --dry-run   # teste sans envoyer d'email
```

Pour l'email : un Gmail + un [mot de passe d'application](https://support.google.com/accounts/answer/185833). Pour l'exécution quotidienne : `run.sh` est prêt pour un planificateur (launchd sur Mac, cron sur Linux).

## Adapter à TA situation

- **Ta ville / tes proches** : `config.json` (`ville_depart_train`, plafonds, durée du séjour).
- **Ta destination** : `destination` (code aéroport IATA, ex. `LIS`, `OPO`, `BCN`).
- **Les villes de départ** couvertes : la table dans `villes.py` (codes aéroport + gare + estimation train) — demande à ton IA de l'adapter à ton pays, c'est un fichier de données.

## Limites honnêtes

- L'API Ryanair utilisée est **non officielle** : elle peut casser un jour, et son usage automatisé est une zone grise de leurs conditions. Usage personnel, cadence douce (1 passage/jour).
- Les prix de l'agrégateur sont **en cache** : toujours vérifier au clic avant d'acheter.
- Le prix du train est une **estimation** + un lien pré-rempli (les sites de train bloquent la lecture automatique).
- L'agent tourne **quand la machine est allumée** — machine éteinte, pas de recherche ce jour-là.

## Licence

MIT — fais-en ce que tu veux.
