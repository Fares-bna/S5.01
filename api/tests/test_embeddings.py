"""Tests du service B (embeddings), sans base ni PyTorch.

La base et le modèle sont remplacés par de faux objets (monkeypatch) :
on vérifie seulement la logique du service.
"""

import pytest

from app.erreurs import ErreurApi
from app.services import embeddings


class FauxModele:
    """Remplace MiniLM : renvoie toujours le même vecteur, quel que soit le texte."""

    def __init__(self, vecteur):
        self.vecteur = vecteur
        self.textes = [] # garde les textes reçus pour les vérifier

    def encode(self, texte, normalize_embeddings=False):
        self.textes.append(texte)
        return self.vecteur


def plainte(id_probleme, vecteur, titre=None):
    """Fabrique une ligne comme celles renvoyées par le dépôt."""
    return {
        "id_probleme": id_probleme,
        "titre": titre,
        "description": f"Complaint number {id_probleme}",
        "gravite": "moderee",
        "type_probleme": "signalement",
        "composants": ["ENGINE"],
        "vecteur": vecteur,
    }


@pytest.fixture
def fausse_base(monkeypatch):
    """Remplace les accès à la base. Renvoie un dict pour choisir les plaintes du test."""
    donnees = {"plaintes": [], "existe": True}

    monkeypatch.setattr(embeddings.depot_commun, "vehicule_existe", lambda id_vehicule: donnees["existe"])
    monkeypatch.setattr(embeddings.depot, "problemes_avec_vecteur", lambda id_vehicule, modele: donnees["plaintes"])
    monkeypatch.setattr(embeddings.depot, "libelles_symptomes", lambda ids: ["Voyant moteur allumé"] if ids else [])
    monkeypatch.setattr(
        embeddings.depot_commun,
        "solutions_des_problemes",
        lambda ids: {ids[0]: [{"id_solution": 1, "libelle": "Contrôler", "description": None}]} if ids else {},
    )
    return donnees


def test_texte_requete_symptomes_puis_description():
    assert embeddings.texte_requete("La voiture broute", ["Voyant moteur allumé"]) == "Voyant moteur allumé. La voiture broute"
    assert embeddings.texte_requete("La voiture broute", []) == "La voiture broute"


def test_plus_proches_classe_et_limite():
    """La plainte la plus proche passe en premier, et on garde au plus `limite` plaintes."""
    lignes = [plainte(1, [0.0, 1.0]), plainte(2, [1.0, 0.0]), plainte(3, [0.6, 0.8])]

    classement = embeddings.plus_proches([1.0, 0.0], lignes, limite=2)

    assert [ligne["id_probleme"] for ligne, _ in classement] == [2, 3]
    assert classement[0][1] == pytest.approx(1.0)
    assert classement[1][1] == pytest.approx(0.6)


def test_sans_vecteur_aucun_resultat_et_modele_non_charge(fausse_base, monkeypatch):
    """Sans vecteur en base, la liste est vide et le modèle n'est jamais chargé."""

    def interdit():
        raise AssertionError("le modèle ne doit pas être chargé")

    monkeypatch.setattr(embeddings, "charger_modele", interdit)

    assert embeddings.recommander(1, "Le voyant moteur est allumé", [2]) == []


def test_format_des_resultats(fausse_base, monkeypatch):
    """Les résultats suivent le contrat : rang, score = similarité, solutions, explication."""
    fausse_base["plaintes"] = [plainte(10, [0.0, 1.0], titre="Fuite"), plainte(20, [1.0, 0.0])]
    modele = FauxModele([1.0, 0.0])
    monkeypatch.setattr(embeddings, "charger_modele", lambda: modele)

    resultats = embeddings.recommander(1, "Le voyant moteur est allumé", [2, 2])

    # symptômes en double comptés une fois, puis la description
    assert modele.textes == ["Voyant moteur allumé. Le voyant moteur est allumé"]

    premier = resultats[0]
    assert premier["rang"] == 1
    assert premier["id_probleme"] == 20
    assert premier["score"] == 1.0
    assert premier["titre"] == "Complaint number 20" # pas de titre : début de la plainte
    assert premier["solutions"][0]["libelle"] == "Contrôler"
    assert premier["explication"] == {
        "composants_correspondants": ["ENGINE"],
        "similarite": 1.0,
        "extrait": "Complaint number 20",
    }

    assert resultats[1]["rang"] == 2
    assert resultats[1]["titre"] == "Fuite"
    assert resultats[1]["solutions"] == []


def test_vehicule_inconnu(fausse_base):
    fausse_base["existe"] = False

    with pytest.raises(ErreurApi) as erreur:
        embeddings.recommander(999999, "Le voyant moteur est allumé", [2])

    assert erreur.value.statut == 404
    assert erreur.value.code == "VEHICULE_INCONNU"
