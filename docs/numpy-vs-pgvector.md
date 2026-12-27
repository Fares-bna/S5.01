# Comparaison de numpy et de pgvector pour l'approche B

## 1. La question

L'approche B classe les plaintes d'un véhicule par similarité avec la demande de l'utilisateur. Aujourd'hui, la base renvoie tous les vecteurs du véhicule et numpy fait le classement. pgvector est une extension de PostgreSQL qui ferait ce classement dans la base. On veut savoir si ça vaut le changement.

## 2. Ce qu'on compare

- **Actuelle.** On lit toutes les plaintes du véhicule avec leurs composants, puis numpy fait le classement.
- **Légère.** On lit seulement les vecteurs, numpy fait le classement, puis on cherche les composants des 5 gagnantes.
- **pgvector.** Le classement est fait par la base, et seulement 5 lignes sont renvoyées.

## 3. Méthode

- Base PostgreSQL 16 dans Docker, avec l'image `pgvector/pgvector:pg16`, sur la même machine (WSL).
- Les trois variantes tournent sur le même serveur, avec les mêmes 140 271 vecteurs.
- Quatre véhicules de tailles différentes, de 30 à 912 plaintes.
- 20 mesures par véhicule après un premier passage ignoré. On garde la médiane et le p95.
- Le temps comprend l'ouverture de la connexion. Il ne comprend pas l'encodage de la requête par le modèle.
- Pas d'index pgvector, car on compare environ 900 vecteurs au maximum par véhicule.

## 4. Résultats de la recherche

Temps en millisecondes, médiane puis p95.

Véhicule 23, 912 plaintes.
- Actuelle, 133,5 puis 139,9.
- Légère, 96,2 puis 100,1.
- pgvector, 17,1 puis 18,6.

Véhicule 410, 586 plaintes.
- Actuelle, 92,1 puis 100,8.
- Légère, 66,7 puis 74,4.
- pgvector, 14,4 puis 16,5.

Véhicule 80, 224 plaintes.
- Actuelle, 42,7 puis 45,5.
- Légère, 33,4 puis 35,5.
- pgvector, 12,9 puis 13,5.

Véhicule 1397, 30 plaintes.
- Actuelle, 14,2 puis 16,4.
- Légère, 13,2 puis 15,0.
- pgvector, 11,0 puis 12,3.

Les 5 résultats sont les mêmes avec numpy et avec pgvector pour les quatre véhicules.

## 5. Mesure de bout en bout

On a aussi mesuré l'API complète avec le script `benchmark/mesurer_temps_reponse.py`. Il envoie 100 requêtes HTTP après 3 requêtes de chauffe, avec l'encodage du modèle compris. L'API tourne en local avec numpy. Les temps sont en millisecondes, médiane puis p95.

Véhicule 23, 912 plaintes.
- Total vu par le client, 320,2 puis 390,1.
- Approche A (heuristique), 41,5 puis 48,0.
- Approche B (embeddings), 226,9 puis 279,0.

Véhicule 1, valeur par défaut du script (61 plaintes).
- Total vu par le client, 195,8 puis 238,4.
- Approche A (heuristique), 36,9 puis 42,1.
- Approche B (embeddings), 115,1 puis 146,0.

Le premier appel après le démarrage de l'API prend entre 6 et 10 secondes (6,3 s et 9,5 s sur deux essais), car il charge le modèle.

## 6. Ce qu'on en tire

- Le calcul numpy est très rapide, moins de 8 ms pour le plus gros véhicule (mesure faite sur la base d'origine, avant la comparaison).
- Le temps se perd dans la lecture des vecteurs et leur conversion en Python. Le serveur ne met que 10 ms pour les lire.
- Le calcul des composants pour toutes les plaintes coûte environ 41 ms sur le plus gros véhicule, alors que 5 plaintes sont affichées.
- pgvector évite le transfert des vecteurs et gagne environ 8 fois sur la recherche du plus gros véhicule.
- Sur un petit véhicule, la différence est faible.
- Sur le plus gros véhicule, l'approche B est environ 5 fois plus lente que l'approche A.
- Si on retire le gain de pgvector sur la recherche (environ 116 ms), l'approche B passerait d'environ 227 ms à environ 110 ms. C'est une estimation, pas une mesure de bout en bout.

## 7. Limites

- Les résultats viennent d'une seule machine.
- Les temps de la recherche sont mesurés en détail sur quatre véhicules seulement. L'égalité des cinq résultats est vérifiée sur 100 véhicules tirés au hasard, avec numpy et avec pgvector.
- Le gain de pgvector sur le temps de bout en bout est estimé, il n'a pas été mesuré avec une API qui utilise pgvector.
- La taille de la table avec la colonne pgvector en plus n'a pas été mesurée.

## 8. Décision proposée

On garde numpy comme base pour la version finale. pgvector reste une option mesurée. Les temps restent courts pour un utilisateur, et le changement toucherait la base, la CI, le schéma et le script d'embeddings quelques jours avant le gel du code.

Une amélioration simple peut se faire sans changer de technologie. Il s'agit de calculer les composants seulement pour les 5 plaintes gagnantes, ce qui fait gagner environ 25 % sur la recherche du plus gros véhicule.

Si l'équipe veut réduire l'écart entre l'approche A et l'approche B dans le tableau de bord, pgvector est la piste qui rapproche le plus les deux temps.

## 9. Si on adoptait pgvector plus tard

- Remplacer l'image `postgres:16` par `pgvector/pgvector:pg16` dans `docker-compose.yml` et dans la CI.
- Ajouter `CREATE EXTENSION vector` et une colonne `vector(384)` dans `bdd/schema.sql`.
- Écrire cette colonne dans `pipeline/embeddings/calculer_embeddings.py`.
- Changer la requête de `api/app/depots/embeddings.py` et adapter les tests.

## 10. Reproduire les mesures

On crée une seconde base avec l'image pgvector, sur le port 5434. La base principale n'est pas touchée.

```
docker compose -p s501vec --env-file .env -f benchmark/docker-compose.pgvector.yml up -d
sleep 10
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' | docker compose -p s501vec --env-file .env -f benchmark/docker-compose.pgvector.yml exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -q -v ON_ERROR_STOP=1'
```

La copie prend quelques minutes et n'affiche rien. Il ne faut pas l'interrompre. Ensuite, on ajoute la colonne pgvector.

```
docker compose -p s501vec --env-file .env -f benchmark/docker-compose.pgvector.yml exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
ALTER TABLE embedding_probleme ADD COLUMN vecteur_pg vector(384);
UPDATE embedding_probleme SET vecteur_pg = vecteur::vector(384);
VACUUM ANALYZE embedding_probleme;
SQL
```

Enfin, on lance la mesure de la recherche. Le script affiche d'abord le nombre de vecteurs pgvector, qui doit être 140271.

```
POSTGRES_PORT=5434 PYTHONPATH=api python benchmark/mesure_pgvector.py
```

Pour la mesure de bout en bout, on lance l'API sur un port libre puis le script de l'équipe.

```
cd api && uvicorn app.main:app --port 8010
python -m benchmark.mesurer_temps_reponse --url http://127.0.0.1:8010 --n 100 --echauffement 3
```

Pour supprimer la base de test après les mesures, on ajoute `down -v` à la commande de départ, avec le même `-p s501vec`.
