"""Calcule les embeddings des problèmes, par lots et de façon incrémentale."""
import argparse
import hashlib

from dotenv import load_dotenv

from pipeline.ingestion.chargement_nhtsa import se_connecter

MODELE = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
TAILLE_LOT = 64


def empreinte(texte: str) -> str:
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


def decouper_en_lots(elements, taille):
    for i in range(0, len(elements), taille):
        yield elements[i:i + taille]


# Même calcul d'empreinte côté SQL que côté Python (sha256 sur l'UTF-8)
REQUETE_A_FAIRE = """
    SELECT p.id_probleme, p.description
    FROM probleme p
    LEFT JOIN embedding_probleme e
           ON e.id_probleme = p.id_probleme AND e.modele = %s
    WHERE e.id_probleme IS NULL
       OR e.empreinte_texte <> encode(sha256(convert_to(p.description, 'UTF8')), 'hex')
    ORDER BY p.id_probleme
"""

REQUETE_UPSERT = """
    INSERT INTO embedding_probleme (id_probleme, modele, empreinte_texte, vecteur)
    VALUES (%s, %s, %s, %s)
    ON CONFLICT (id_probleme, modele) DO UPDATE
    SET empreinte_texte = EXCLUDED.empreinte_texte,
        vecteur = EXCLUDED.vecteur,
        date_calcul = now()
"""


def main():
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--limite", type=int, default=None, help="pour tester sur peu de lignes")
    args = parser.parse_args()

    with se_connecter() as conn:
        a_faire = conn.execute(REQUETE_A_FAIRE, (MODELE,)).fetchall()
        if args.limite:
            a_faire = a_faire[:args.limite]
        print(f"{len(a_faire)} problème(s) à encoder")
        if not a_faire:
            return

        from sentence_transformers import (
            SentenceTransformer,  # importé ici : les tests n'ont pas besoin de PyTorch
        )
        modele = SentenceTransformer(MODELE, device="cpu")
        fait = 0
        for lot in decouper_en_lots(a_faire, TAILLE_LOT):
            textes = [description for _, description in lot]
            vecteurs = modele.encode(textes, normalize_embeddings=True)
            conn.cursor().executemany(
                REQUETE_UPSERT,
                [(id_p, MODELE, empreinte(t), v.tolist())
                 for (id_p, t), v in zip(lot, vecteurs)],
            )
            conn.commit()  # un commit par lot : on peut interrompre et reprendre
            fait += len(lot)
            print(f"{fait}/{len(a_faire)}", end="\r")
        print()


if __name__ == "__main__":
    main()
