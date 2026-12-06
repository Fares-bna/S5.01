
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app) # création client test à partir de FastAPI

def trouver_vehicule_power_train():
    """Retourne un véhicule ayant un problème lié au POWER TRAIN."""
    from app.depots.recommandation import connexion

    connexion_db = connexion()
    curseur = connexion_db.cursor()

    curseur.execute("""
        SELECT v.id_vehicule
        FROM vehicule v
        JOIN vehicule_probleme vp ON vp.id_vehicule = v.id_vehicule
        JOIN probleme_composant pc ON pc.id_probleme = vp.id_probleme
        JOIN composant c ON c.id_composant = pc.id_composant
        WHERE c.categorie = 'POWER TRAIN'
        GROUP BY v.id_vehicule
        ORDER BY v.id_vehicule
        LIMIT 1
    """)

    vehicule = curseur.fetchone()
    connexion_db.close()

    assert vehicule is not None
    return vehicule["id_vehicule"]


def trouver_vehicule_freins_pneus():
    """Retourne un véhicule ayant des problèmes de freins et de pneus."""
    from app.depots.recommandation import connexion

    connexion_db = connexion()
    curseur = connexion_db.cursor()

    curseur.execute("""
        SELECT v.id_vehicule
        FROM vehicule v
        JOIN vehicule_probleme vp ON vp.id_vehicule = v.id_vehicule
        JOIN probleme_composant pc ON pc.id_probleme = vp.id_probleme
        JOIN composant c ON c.id_composant = pc.id_composant
        WHERE c.categorie IN ('SERVICE BRAKES', 'TIRES', 'WHEELS')
        GROUP BY v.id_vehicule
        HAVING COUNT(DISTINCT CASE
            WHEN c.categorie = 'SERVICE BRAKES' THEN c.categorie
        END) > 0
        AND COUNT(DISTINCT CASE
            WHEN c.categorie IN ('TIRES', 'WHEELS') THEN c.categorie
        END) > 0
        ORDER BY v.id_vehicule
        LIMIT 1
    """)

    vehicule = curseur.fetchone()
    connexion_db.close()

    assert vehicule is not None
    return vehicule["id_vehicule"]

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

def test_recommandation_s3_s10_essence_manuelle():
    """S3 + S10 doivent utiliser les poids de C5 pour une essence manuelle."""
    response = client.post(
        "/api/recommandations",
        json={
            "id_vehicule": trouver_vehicule_power_train(),
            "description": "La voiture perd de la puissance et les vitesses passent mal",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [3, 10],
        },
    )

    assert response.status_code == 200

    resultats = response.json()["heuristique"]["resultats"]

    assert 1 <= len(resultats) <= 5

    assert resultats[0]["explication"]["cause"] == "C5"
    assert resultats[0]["score"] == 0.45

    assert resultats[0]["explication"]["contributions"] == [
    {"id_symptome": 3, "points": 32.2},
    {"id_symptome": 10, "points": 65.2},

]


def test_recommandation_s7_c2_et_c11():
    """S7 doit proposer C2 et C11, avec C2 avant C11."""
    response = client.post(
        "/api/recommandations",
        json={
            "id_vehicule": trouver_vehicule_freins_pneus(),
            "description": "La voiture vibre dans le volant",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [7],
        },
    )

    assert response.status_code == 200


    resultats = response.json()["heuristique"]["resultats"]

    causes = [resultat["explication"]["cause"] for resultat in resultats]

    assert "C2" in causes
    assert "C11" in causes
    assert causes.index("C2") < causes.index("C11")
    
