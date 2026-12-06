
from fastapi.testclient import TestClient

from app.main import app

from app.services import heuristique

client = TestClient(app) # création client test à partir de FastAPI


def test_recommandation_valide():
    """Une requête valide doit retourner une réponse 200."""
    response = client.post( # envoi requete POST
        "/api/recommandations",
        json={
            "id_vehicule": 1,
            "description": "Le voyant moteur est allumé",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [2],
        },
    )

    assert response.status_code == 200


def test_recommandation_vehicule_inconnu():
    """Un véhicule inexistant doit retourner une erreur 404."""
    response = client.post(
        "/api/recommandations",
        json={
            "id_vehicule": 999999,
            "description": "Le voyant moteur est allumé",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [2],
        },
    )

    assert response.status_code == 404
    assert response.json()["erreur"]["code"] == "VEHICULE_INCONNU"


def test_recommandation_requete_invalide():
    """Une requête qui ne respecte pas le contrat doit retourner 422."""
    response = client.post(
        "/api/recommandations",
        json={
            "id_vehicule": 1,
            "description": "",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [2],
        },
    )

    assert response.status_code == 422
    assert response.json()["erreur"]["code"] == "REQUETE_INVALIDE"


def test_structure_reponse():
    """La réponse doit contenir les deux approches prévues par le contrat."""
    response = client.post(
        "/api/recommandations",
        json={
            "id_vehicule": 1,
            "description": "Le voyant moteur est allumé",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [2],
        },
    )
    data = response.json() # reponse sous format dico
    
    assert "id_requete" in data
    assert "heuristique" in data
    assert "embeddings" in data
    
    assert "temps_calcul_ms" in data["heuristique"]
    assert "nb_resultats" in data["heuristique"]
    assert "resultats" in data["heuristique"]

def test_recommandation_s3_s10_essence_manuelle(monkeypatch):
    """S3 + S10 doivent utiliser les poids de C5 pour une essence manuelle."""

    causes = [
        {
            "id_cause": "C5",
            "libelle": "Embrayage usé",
            "urgence": "garage_rapidement",
            "score": 97.4,
            "pourcentage": 45,
            "nb_plaintes": 10003,
            "contributions": [
                {"id_symptome": 3, "points": 32.2},
                {"id_symptome": 10, "points": 65.2},
            ],
        }
    ]

    problemes = [
        {
            "id_cause": "C5",
            "id_probleme": 1,
            "categorie": "POWER TRAIN",
            "titre": "Problème de transmission",
            "description": "La transmission présente un problème.",
            "gravite": "moderee",
            "type_probleme": "signalement",
            "nb_signalements": 2,
        }
    ]

    monkeypatch.setattr(
        heuristique.depot,
        "vehicule_existe",
        lambda id_vehicule: True,
    )
    monkeypatch.setattr(
        heuristique,
        "classer_causes",
        lambda *args: causes,
    )
    monkeypatch.setattr(
        heuristique.depot,
        "problemes_par_causes",
        lambda *args: problemes,
    )
    monkeypatch.setattr(
        heuristique.depot,
        "solutions_des_problemes",
        lambda *args: {},
    )

    resultats = heuristique.recommander(
        id_vehicule=1,
        symptomes=[3, 10],
        carburant="essence",
        boite="manuelle",
        limite=5,
    )

    assert 1 <= len(resultats) <= 5
    assert resultats[0]["explication"]["cause"] == "C5"
    assert resultats[0]["score"] == 0.45

    assert resultats[0]["explication"]["contributions"] == [
        {"id_symptome": 3, "points": 32.2},
        {"id_symptome": 10, "points": 65.2},
    ]

def test_recommandation_s7_c2_et_c11(monkeypatch):
    """S7 doit entrelacer les problèmes de C2 et C11."""

    causes = [
        {
            "id_cause": "C2",
            "libelle": "Plaquettes ou disques de frein usés",
            "urgence": "ne_pas_rouler",
            "score": 9.4,
            "pourcentage": 60,
            "nb_plaintes": 568,
            "contributions": [
                {"id_symptome": 7, "points": 9.4}
            ],
        },
        {
            "id_cause": "C11",
            "libelle": "Pneus usés ou roues mal équilibrées",
            "urgence": "garage_rapidement",
            "score": 6.0,
            "pourcentage": 40,
            "nb_plaintes": 373,
            "contributions": [
                {"id_symptome": 7, "points": 6.0}
            ],
        },
    ]

    problemes = [
        {
            "id_cause": "C2",
            "id_probleme": 1,
            "categorie": "SERVICE BRAKES",
            "titre": "Problème de frein",
            "description": "Les freins présentent un problème.",
            "gravite": "moderee",
            "type_probleme": "signalement",
            "nb_signalements": 2,
        },
        {
            "id_cause": "C2",
            "id_probleme": 2,
            "categorie": "SERVICE BRAKES",
            "titre": "Freinage difficile",
            "description": "Le freinage est difficile.",
            "gravite": "faible",
            "type_probleme": "signalement",
            "nb_signalements": 1,
        },
        {
            "id_cause": "C11",
            "id_probleme": 3,
            "categorie": "TIRES",
            "titre": "Problème de pneu",
            "description": "Un pneu est usé.",
            "gravite": "moderee",
            "type_probleme": "signalement",
            "nb_signalements": 2,
        },
        {
            "id_cause": "C11",
            "id_probleme": 4,
            "categorie": "WHEELS",
            "titre": "Problème de roue",
            "description": "Une roue présente un problème.",
            "gravite": "faible",
            "type_probleme": "signalement",
            "nb_signalements": 1,
        },
    ]

    monkeypatch.setattr(heuristique.depot, "vehicule_existe", lambda id_vehicule: True)
    monkeypatch.setattr(heuristique, "classer_causes", lambda *args: causes)
    monkeypatch.setattr(
        heuristique.depot,
        "problemes_par_causes",
        lambda *args: problemes,
    )
    monkeypatch.setattr(
        heuristique.depot,
        "solutions_des_problemes",
        lambda *args: {},
    )

    resultats = heuristique.recommander(
        id_vehicule=1,
        symptomes=[7],
        carburant="essence",
        boite="manuelle",
        limite=3,
    )

    causes_resultats = [
        resultat["explication"]["cause"]
        for resultat in resultats
    ]

    assert causes_resultats == ["C2", "C11", "C2"]