# Décision : Intégration de RappelConso V2 (rappels officiels)

**Date :** 17 décembre 2026  
**Dépôt GitHub :** `Fares-bna/S5.01`  
**Branche :** `docs/decision-rappelconso`  
**Responsable (65 %) :** Ciffedinne Mahdjoub  
**Partenaire (35 %) :** Yasmine Ait Salah  
**Contexte :** Étape 3 — Tâche « RappelConso, ou plan B (rappels NHTSA, Safety Gate) » (11–19 déc.)

---

## 1. Problème et objectif

Actuellement, la base PostgreSQL de **DiagDuo.** repose uniquement sur les plaintes américaines de la **NHTSA** (140 271 plaintes, 7 360 véhicules, 503 composants). Deux limites ont été relevées :
1. **Rappels officiels constructeurs :** l'utilisateur doit savoir si une réparation peut être prise en charge par un rappel constructeur.
2. **Véhicules européens et diesel :** le jeu NHTSA couvre surtout le marché américain et contient très peu de véhicules diesel (1 plainte dans l'échantillon initial de 996).

Le schéma actuel dans `bdd/schema.sql` est déjà prêt à recevoir une nouvelle source grâce à la table `source_donnees` (qui mentionne `'RappelConso'`) et à la contrainte `type_probleme IN ('rappel', 'signalement')` sur la table `probleme`.

---

## 2. Vérification technique et juridique

- **Source vérifiée :** `RappelConso V2 - Rappels de produits` sur `data.gouv.fr` (`rappelconso-v2-gtin-espaces.csv`, 24,9 Mo).
- **Constat site grand public :** au 17 décembre 2026 à 16h01, `rappel.conso.gouv.fr` affichait « Site en maintenance », mais le jeu de données officiel reste pleinement accessible, consultable et téléchargeable sur `data.gouv.fr`.
- **Diffuseur / Créateur :** Ministères économiques et financiers / DGCCRF (avec DGAL, DGEC, DGPR).
- **Licence exacte vérifiée :** **Licence Ouverte / Open Licence version 2.0** (compatible avec la licence MIT du projet DiagDuo).
- **Dernière mise à jour :** 14 décembre 2026 (aperçu mis à jour le 16 décembre 2026).
- **Volume total du fichier :** 19 477 lignes, 34 colonnes.
- **Volume filtré sur `categorie_produit` contenant `"automo"` :** **1 937 lignes** (`automobiles et moyens de déplacement` / `automobiles, motos, scooters`).
- **Pertinence pour DiagDuo :**
  - **Modèles européens et français présents :** Citroën (C3 Aircross, C3 V5), Audi (Q3), Ford (Focus, C-Max, Transit), Opel/Vauxhall (Movano), Cupra, Porsche, Jaguar Land Rover, Toyota/Lexus, etc.
  - **Motorisations diesel présentes :** rappels liés au filtre à particules diesel (DPF) et à des moteurs diesel.
  - **Champs utiles identifiés :** `marque_produit`, `modeles_ou_references`, `identification_produits`, `motif_rappel`, `risques_encourus`, `rappel_guid`, `libelle`, `id`, lien officiel vers la fiche de rappel.
- **Points d'attention / limites techniques :** la catégorie inclut également des motos/scooters (ex. Honda CRF, Triumph TF450-E) qu'il faudra filtrer lors de l'ingestion, et les colonnes `nature_juridique_rappel`, `conditionnements` et dates de commercialisation sont souvent à `null` pour cette catégorie. Ce jeu n'inclut pas les données européennes RAPEX / Safety Gate.

---

## 3. Décision retenue et plan d'action

- **Source retenue :** **Plan A — RappelConso V2 (`data.gouv.fr`, fichier `rappelconso-v2-gtin-espaces.csv`)**.
- **Justification :** Malgré la maintenance temporaire du site grand public, les données brutes sont à jour (14 décembre 2026), sous **Licence Ouverte 2.0** compatible MIT, et contiennent **1 937 rappels automobiles** couvrant des marques européennes et des motorisations **diesel**. Le Plan B (Safety Gate / NHTSA recalls) n'est donc pas nécessaire pour répondre au besoin initial, mais pourra rester une piste d'évolution future.
- **Plan d'action avant le gel du code (13 janvier 2027) :**
  1. Mettre à jour `docs/licences.md` pour confirmer la licence **Licence Ouverte / Open Licence version 2.0** de RappelConso V2.
  2. Ajouter `'RappelConso'` dans la table `source_donnees` (`bdd/schema.sql`).
  3. Filtrer les 1 937 lignes pour exclure les motos/scooters et ingérer les rappels automobiles dans `probleme` (`type_probleme = 'rappel'`), `vehicule` et `composant` via le pipeline existant (`pipeline/ingestion/`).
