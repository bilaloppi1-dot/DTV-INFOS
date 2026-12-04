# DTV INFOS

Site d'actualités : monde, Afrique de l'Ouest, économie, sport (résultats et classements) et reportages vidéo animés.
Mis à jour toutes les heures.

Site en ligne : https://bilaloppi1-dot.github.io/DTV-INFOS/

- `articles.json` : l'édition en cours (articles, fil « Le direct », sport, vidéos, marchés).
- `tools/template.html` : le modèle de la page.
- `tools/photos.py` : choisit pour chaque article et chaque plan de reportage vidéo une photo libre de droits sur Wikimedia Commons (champ `photo` = mots-clés), écrit `photos/` et `photos.json` (auteur, licence, lien).
- `tools/build.py` : regénère `index.html`, `sitemap.xml` et `robots.txt` à partir du modèle et de `articles.json`.
