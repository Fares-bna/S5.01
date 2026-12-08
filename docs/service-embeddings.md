# Service B : recommandation par embeddings

## Quoi

`POST /api/recommandations` lance maintenant les deux approches. L'approche B (`api/app/services/embeddings.py`) :

1. récupère les plaintes du véhicule choisi qui ont déjà un vecteur (`api/app/depots/embeddings.py`, table `embedding_probleme`) ;
2. assemble les libellés des symptômes cochés et la description (« Voyant moteur allumé. La voiture broute ») ;
3. transforme ce texte en vecteur avec MiniLM (le même modèle que le précalcul, voir `docs/choix-modele.md`) ;
4. calcule la similarité avec chaque plainte (produit scalaire, les vecteurs étant normalisés) et garde les 5 plus proches ;
5. renvoie ces plaintes au format du contrat : `score` et `explication.similarite` valent la similarité, `explication.extrait` le début de la plainte, `explication.composants_correspondants` les catégories de composants de la plainte (même champ que l'heuristique, pour que le front affiche les deux de la même façon).

Chaque appel enregistre aussi, pour les deux approches, le temps de calcul et le classement dans `execution_recommandation` et `resultat_recommandation` : ce sont les tables lues par les vues du tableau de bord.

## Pourquoi ces choix

- **Seulement les plaintes du véhicule** : comme l'approche A, pour que les deux approches soient comparées sur les mêmes données.
- **Modèle chargé une fois** (au premier appel), puis gardé en mémoire : le charger à chaque requête prendrait plusieurs secondes.
- **Vecteurs lus en base à chaque requête**, seulement pour le véhicule : peu de vecteurs à chaque fois, au lieu de garder les 140 271 en mémoire (286 Mo).
- **Pas de vecteur, pas de modèle** : si le précalcul n'a pas été lancé, l'approche B renvoie une liste vide sans charger le modèle. C'est ce qui permet aux tests et à la CI de tourner sans PyTorch.

## Pièges et limites

- Il faut avoir lancé `python -m pipeline.embeddings.calculer_embeddings` après l'ingestion, sinon l'approche B ne renvoie rien.
- Le premier appel après le démarrage de l'API est lent (chargement du modèle, et téléchargement au tout premier lancement) : son temps est enregistré tel quel dans les métriques.
- `sentence-transformers` (donc PyTorch) est ajouté à `api/requirements.txt` : l'image Docker de l'API devient bien plus lourde.
- Le score de B (similarité) et celui de A (part des points) ne se comparent pas entre eux.
