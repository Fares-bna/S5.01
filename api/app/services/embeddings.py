"""Approche B : recommandation par embeddings.

Le texte de l'utilisateur (symptômes cochés + description) est transformé en vecteur
par le modèle MiniLM, puis comparé aux vecteurs déjà calculés des plaintes du véhicule.
Les plaintes les plus proches (similarité cosinus) sont renvoyées.
"""

import numpy as np

from app.depots import embeddings as depot
from app.depots import recommandation as depot_commun
from app.erreurs import ErreurApi
from app.services.heuristique import _extrait # même découpage des textes que l'approche A


# Même modèle que le précalcul (pipeline/embeddings/calculer_embeddings.py), choix dans docs/choix-modele.md
MODELE = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

LIMITE = 5 # nombre maximum de résultats, comme l'approche A (contrat d'API)

_modele = None # le modèle chargé, gardé en mémoire entre deux requêtes


def charger_modele():
    """Charge le modèle au premier appel seulement, puis réutilise le même.

    Le chargement prend plusieurs secondes : le refaire à chaque requête serait trop lent.
    """

    global _modele # on modifie la variable du module, pas une variable locale

    if _modele is None:
        # import ici : les tests et la CI n'ont pas besoin de PyTorch
        from sentence_transformers import SentenceTransformer
        _modele = SentenceTransformer(MODELE, device="cpu")

    return _modele


def texte_requete(description: str, libelles: list[str]) -> str:
    """Assemble les symptômes cochés et la description en un seul texte.

    ["Voyant moteur allumé"], "La voiture broute" -> "Voyant moteur allumé. La voiture broute"
    """

    return ". ".join([*libelles, description])


def plus_proches(vecteur_requete, lignes: list[dict], limite: int) -> list[tuple[dict, float]]:
    """Classe les plaintes de la plus proche à la moins proche du texte de l'utilisateur.

    Les vecteurs sont normalisés (longueur 1) : la similarité cosinus
    est alors un simple produit scalaire.
    """

    # Une ligne par plainte, 384 colonnes : la matrice des vecteurs
    matrice = np.array([ligne["vecteur"] for ligne in lignes], dtype=np.float32)

    # @ = produit matriciel : une similarité par plainte, en une seule opération
    similarites = matrice @ np.asarray(vecteur_requete, dtype=np.float32)

    # argsort trie par ordre croissant, d'où le « - » pour avoir la plus proche en premier
    # kind="stable" : en cas d'égalité, l'ordre de la base est gardé
    ordre = np.argsort(-similarites, kind="stable")[:limite]

    return [(lignes[i], float(similarites[i])) for i in ordre]


def recommander(
    id_vehicule: int,
    description: str,
    symptomes: list[int],
    limite: int = LIMITE,
) -> list[dict]:
    """Retourne les plaintes du véhicule les plus proches du texte de l'utilisateur."""

    if not depot_commun.vehicule_existe(id_vehicule): # même erreur que l'approche A
        raise ErreurApi(
            404,
            "VEHICULE_INCONNU",
            f"Aucun véhicule avec l'id {id_vehicule}.",
        )

    # On ne cherche que parmi les plaintes du véhicule choisi, comme l'approche A
    lignes = depot.problemes_avec_vecteur(id_vehicule, MODELE)

    # Aucun vecteur (précalcul pas encore lancé, ou véhicule sans plainte) :
    # pas de résultat, et pas besoin de charger le modèle
    if not lignes:
        return []

    texte = texte_requete(description, depot.libelles_symptomes(list(dict.fromkeys(symptomes))))

    # normalize_embeddings=True : comme pour les plaintes, le vecteur a une longueur de 1
    vecteur_requete = charger_modele().encode(texte, normalize_embeddings=True)

    meilleures = plus_proches(vecteur_requete, lignes, limite)

    solutions = depot_commun.solutions_des_problemes(
        [ligne["id_probleme"] for ligne, _ in meilleures]
    )

    resultats = []

    for rang, (ligne, similarite) in enumerate(meilleures, start=1):
        similarite = round(similarite, 2)

        resultats.append({
            "rang": rang,
            "score": similarite, # pour l'approche B, le score est la similarité
            "id_probleme": ligne["id_probleme"],
            "titre": ligne["titre"] or _extrait(ligne["description"], 80),
            "gravite": ligne["gravite"],
            "type_probleme": ligne["type_probleme"],
            "solutions": solutions.get(ligne["id_probleme"], []),
            "explication": { # « Pourquoi ? » : composants, similarité et début de la plainte
                "composants_correspondants": ligne["composants"], # même champ que l'heuristique
                "similarite": similarite,
                "extrait": _extrait(ligne["description"], 200),
            },
        })

    return resultats
