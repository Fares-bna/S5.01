# Licences et attributions

Ce fichier liste ce que le projet utilise (données, modèle, bibliothèques, outils), la licence de chaque élément et ce qu'on doit faire pour la respecter. Il a été fait le 8 décembre 2026. Il faut le mettre à jour quand on ajoute une dépendance ou une source.

## 1. Licence du projet

Le projet est publié sous licence MIT (voir `README.md`). Toutes les licences ci-dessous sont compatibles avec cette licence, pour l'usage qu'on en fait.

## 2. Données

| Source | Utilisation | Licence | Ce qu'on fait |
|---|---|---|---|
| NHTSA, fichier des plaintes 2025-2026 (`COMPLAINTS_RECEIVED_2025-2026`) | Plaintes de conducteurs américains, base de nos recommandations | Domaine public américain (étiquette `us-pd` du catalogue data.gov) | On cite la source. Fichier téléchargé le 4 novembre 2026 (voir `docs/fiche-sources.md`) |
| Échantillon NHTSA (`data/echantillon`) | Morceau du même fichier, utilisé pour les tests et la CI | Domaine public américain, comme le fichier d origine | On cite la NHTSA |

Le catalogue data.gov classe les jeux de plaintes de la NHTSA en domaine public. Notre fichier vient du site de la NHTSA, la licence est reprise des jeux de plaintes du catalogue data.gov, qui décrivent les mêmes données. Lien du catalogue https://catalog.data.gov/dataset/nhtsas-office-of-defects-investigation-odi-complaints-complaints-flat-file

### Sources prévues ou à confirmer

Le détail est dans `docs/fiche-sources.md`.

| Source | Ce qu'on sait | Décision |
|---|---|---|
| ADEME (data.gouv.fr) | Licence Ouverte selon la fiche des sources | Citer l'ADEME et la date de mise à jour si on l'utilise |
| fueleconomy.gov (EPA) | La page n'affiche pas de licence | On ne l'utilise pas tant que la licence n'est pas confirmée |
| RappelConso | Licence Etalab 2.0 selon Fares, pas encore vérifiée | À vérifier pendant la tâche du 11 au 19 décembre |

## 3. Modèle d'embeddings

| Modèle | Licence | Ce qu'on fait |
|---|---|---|
| `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | Apache 2.0 | On ne redistribue pas le modèle, il est téléchargé depuis Hugging Face au premier calcul. On cite son nom et sa licence |

## 4. Bibliothèques Python

Les licences viennent de l'outil `pip-licenses`, lancé sur l'environnement du projet. Seules les bibliothèques qu'on utilise directement sont listées.

| Bibliothèque | Version | Licence | Rôle |
|---|---|---|---|
| fastapi | 0.162.7 | MIT | API |
| starlette | 1.10.0 | BSD-3-Clause | Base de FastAPI |
| uvicorn | 0.54.0 | BSD-3-Clause | Serveur de l'API |
| pydantic | 2.14.3 | MIT | Validation des données |
| psycopg et psycopg-binary | 3.3.9 | LGPL-3.0 | Connexion à PostgreSQL |
| python-dotenv | 1.2.4 | BSD-3-Clause | Lecture du fichier `.env` |
| pandas | 3.1.1 | BSD-3-Clause | Lecture et transformation des plaintes |
| numpy | 2.5.4 | BSD-3-Clause et autres licences permissives | Calcul des similarités |
| pandera | 0.36.0 | MIT | Validation des données |
| sentence-transformers | 6.3.0 | Apache 2.0 | Calcul des embeddings |
| psutil | 7.2.2 | BSD-3-Clause | Mesures du benchmark |
| pytest | 9.2.0 | MIT | Tests |
| ruff | 0.17.6 | MIT | Contrôle du style du code (CI) |

Deux dépendances lourdes viennent avec sentence-transformers. Il s'agit de torch (version 2.15.0 pour processeur, Apache 2.0 et autres licences permissives) et de transformers (5.24.1, Apache 2.0).

### Le cas de psycopg

psycopg est sous LGPL-3.0, une licence plus stricte que les autres. On l'utilise comme bibliothèque, sans la modifier, ce que la licence permet dans un projet MIT. Si on modifiait psycopg, il faudrait publier ces changements sous la même licence.

## 5. Outils et images

| Outil | Licence | Utilisation |
|---|---|---|
| PostgreSQL 16 | PostgreSQL License, proche des licences BSD et MIT | Base de données (image `postgres 16`) |
| Python 3.12 | Python Software Foundation License version 2 | Langage du projet (image `python 3.12 slim`) |

## 6. Ce qu'on doit faire pour respecter ces licences

- Garder la licence MIT et son texte dans le dépôt.
- Citer la NHTSA comme source des plaintes dans le README et dans les rapports.
- Citer le modèle MiniLM et sa licence Apache 2.0 dans les rapports.
- Ne pas utiliser fueleconomy.gov ni RappelConso avant d'avoir confirmé leur licence.
- Relancer la commande ci-dessous quand on change les dépendances, puis mettre ce fichier à jour.

```
pip install pip-licenses
pip-licenses --from=mixed --format=markdown --with-urls
```
