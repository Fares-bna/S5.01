# Embeddings des problèmes : calcul par lots et incrémental

## À quoi ça sert

L'approche B compare la description d'un problème écrite par l'utilisateur aux plaintes NHTSA par similarité de sens. Pour cela, chaque plainte de la table `probleme` est transformée en un vecteur (un embedding) calculé une fois et stocké en base.

## Modèle

`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (choix détaillé dans `docs/choix-modele.md`) : 384 dimensions, multilingue, licence Apache 2.0, tourne sur processeur. Les vecteurs sont normalisés : la similarité cosinus est alors un simple produit scalaire.

## Stockage

Table `embedding_probleme` (dans `bdd/schema.sql`) :

| Colonne | Rôle |
|---|---|
| `id_probleme` | plainte concernée (clé étrangère vers `probleme`) |
| `modele` | nom du modèle qui a produit le vecteur |
| `empreinte_texte` | sha256 de `probleme.description` au moment du calcul |
| `vecteur` | tableau de 384 réels (`REAL[]`) |
| `date_calcul` | date du calcul |

La clé primaire est `(id_probleme, modele)` : on peut garder plusieurs modèles côte à côte. Pas de pgvector pour cette première version : le PostgreSQL du projet est `postgres:16` standard. Taille actuelle : 286 Mo pour 140 271 vecteurs.

## Calcul par lots

`python -m pipeline.embeddings.calculer_embeddings` encode les textes par lots de 64 et fait un commit après chaque lot. Une interruption (Ctrl+C, coupure) ne fait donc perdre qu'un lot, et la relance reprend là où le calcul s'est arrêté. Option `--limite N` pour tester sur peu de lignes.

## Incrémental

Un calcul complet prend plus d'une heure sur un PC portable, d'où l'intérêt de l'incrémental. Le script ne calcule que les problèmes qui n'ont pas de vecteur pour le modèle, ou dont le texte a changé depuis le calcul (empreinte différente, comparée directement en SQL). Un rechargement des données NHTSA ne recalcule donc que ce qui est nouveau ou modifié. Changer de modèle recalcule tout, sans effacer les vecteurs de l'ancien.

## Résultats mesurés

- Premier passage complet : 140 271 vecteurs de 384 dimensions, durée environ 1 h 40 (estimée à partir des dates de calcul, sous WSL) sur un PC portable, processeur seul.
- Deuxième passage : « 0 problème(s) à encoder ».
- Test du texte modifié : un seul problème est recalculé.

## Limites

- Le modèle lit au plus 128 tokens : les plaintes plus longues sont tronquées, la fin du texte n'est pas prise en compte.
- Le stockage en tableau de réels ne permet pas de recherche par index : la recherche des plaintes les plus proches se fait par calcul sur les vecteurs (numpy). Passer à pgvector est une piste à comparer (tâche « numpy contre pgvector »).
- PyTorch alourdit l'image Docker : on installe la version processeur.
