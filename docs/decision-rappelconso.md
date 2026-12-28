# Décision : Intégration de RappelConso V2 (rappels officiels)

**Date :** 17 décembre 2026  
**Dépôt GitHub :** `Fares-bna/S5.01`  
**Branche :** `docs/decision-rappelconso`  
**Responsable (65 %) :** Ciffedinne Mahdjoub  
**Partenaire (35 %) :** Yasmine Ait Salah (livrable : relecture écrite)  
**Contexte :** Étape 3 — Tâche « RappelConso, ou plan B (rappels NHTSA, Safety Gate) » (11–19 déc.)

---

## 1. Problème et objectif

Actuellement, la base PostgreSQL de **DiagDuo.** repose uniquement sur les plaintes américaines de la **NHTSA** (140 271 plaintes, 7 360 véhicules, 503 composants). Deux limites ont été relevées :
1. **Rappels officiels constructeurs :** l'utilisateur doit savoir si une réparation peut être prise en charge par un rappel constructeur.
2. **Véhicules européens et diesel :** le jeu NHTSA couvre surtout le marché américain. La colonne `FUEL_TYPE` étant vide à 100 % dans NHTSA (`docs/fiche-sources.md`), les seuls indices diesel proviennent de la catégorie `FUEL SYSTEM, DIESEL` : **1 plainte sur 996** dans l'échantillon initial et **335 plaintes sur le fichier complet** (`docs/fiche-table-causes-composants.md`).

Le schéma actuel dans `bdd/schema.sql` est **prévu pour recevoir RappelConso** (nom mentionné en commentaire de la table `source_donnees`, et contrainte `type_probleme IN ('rappel', 'signalement')` sur `probleme`), **mais la source n'y est pas encore insérée** (seul `chargement_nhtsa.py` insère une source aujourd'hui).

---

## 2. Vérification technique et juridique

- **Source vérifiée :** `RappelConso V2 - Rappels de produits` sur `data.gouv.fr` (`rappelconso-v2-gtin-espaces.csv`, 24,9 Mo).
- **Constat site grand public :** au 17 décembre 2026 à 16h01, `rappel.conso.gouv.fr` affichait « Site en maintenance », mais le jeu de données officiel reste accessible et téléchargeable sur `data.gouv.fr`.
- **Diffuseur / Créateur :** Ministères économiques et financiers / DGCCRF (avec DGAL, DGEC, DGPR).
- **Licence exacte vérifiée :** **Licence Ouverte / Open Licence version 2.0** (confirmée avec Yasmine ; compatible avec la licence MIT du projet DiagDuo).
- **Date de relevé / téléchargement :** relevé effectué le **14 décembre 2026** (aperçu mis à jour le 16 décembre ; jeu vivant mis à jour en continu sur `data.gouv.fr`, dernière mise à jour constatée le 27 décembre).
- **Volume total du fichier téléchargé (au 14/12/2026) :** **19 477 lignes**, **34 colonnes**.
- **Volume filtré sur `categorie_produit` contenant `"automo"` :** **1 937 lignes** dans la catégorie `automobiles et moyens de déplacement` / `automobiles, motos, scooters`. **Ce chiffre inclut des motos et scooters** (ex. Honda CRF, Triumph TF450-E) : le nombre final de rappels strictement automobiles sera donc inférieur après filtrage à l'ingestion.
- **Point de vigilance sur le GTIN :** le fichier utilisé est `rappelconso-v2-gtin-espaces.csv` issu du jeu « RappelConso V2 - Rappels de produits » (qui présente les produits triés par GTIN / code-barres). Les rappels automobiles étant dépourvus de GTIN classique, ce jeu **peut ne pas être exhaustif** et n'inclut pas les alertes européennes **RAPEX / Safety Gate**.
- **Pertinence pour DiagDuo :**
  - **Modèles européens et français présents :** Citroën (C3 Aircross, C3 V5), Audi (Q3), Ford (Focus, C-Max, Transit), Opel/Vauxhall (Movano), Cupra, Porsche, Jaguar Land Rover, Toyota/Lexus, etc.
  - **Motorisations diesel présentes :** rappels liés au filtre à particules diesel (DPF) et à des moteurs diesel.
  - **Champs utiles identifiés :** `marque_produit`, `modeles_ou_references`, `identification_produits`, `motif_rappel`, `risques_encourus`, `rappel_guid`, `libelle`, `id`, lien officiel vers la fiche de rappel.
- **Autres limites techniques :** les colonnes `nature_juridique_rappel`, `conditionnements` et dates de commercialisation sont souvent à `null` pour cette catégorie.

---

## 3. Choix d'intégration avec nos tables (`probleme`, `vehicule`, `composant`)

Les 503 composants actuels de la table `composant` proviennent des catégories américaines **NHTSA** (`COMPDESC`), alors qu'un rappel RappelConso fournit une **marque**, un **modèle** et un **motif en français** (sans code composant NHTSA).

**Décision d'architecture pour l'ingestion :**
- Les rappels RappelConso seront insérés dans **`probleme`** (avec `type_probleme = 'rappel'`) et reliés à **`vehicule`** via **`vehicule_probleme`** (en normalisant marque/modèle).
- **Liaison avec `composant` :** pour éviter de polluer les 503 composants NHTSA ou de créer des faux liens, on **ne crée pas de liaison automatique obligatoire dans `probleme_composant` en v1**. Les rappels restent affichables à partir du véhicule (`vehicule_probleme`) et du motif (`motif_rappel`). Une correspondance par mots-clés (ex. *airbag*, *frein*, *DPF*, *carburant*) vers nos catégories de composants pourra être ajoutée en évolution ultérieure si le temps le permet.

---

## 4. Décision retenue et planning avant le gel du code (13 janvier 2027)

- **Source retenue :** **Plan A — RappelConso V2 (`data.gouv.fr`, fichier `rappelconso-v2-gtin-espaces.csv`)**.
- **Justification :** Licence Ouverte 2.0 confirmée et compatible MIT, et **1 937 lignes** filtrées sur `"automo"` (motos/scooters à exclure à l'ingestion) couvrant des marques européennes et des motorisations **diesel**. Le Plan B (**Safety Gate / RAPEX** ou **NHTSA recalls**) reste en réserve si l'incomplétude liée au GTIN s'avère bloquante.

| Étape | Action | Responsable | Échéance |
| :--- | :--- | :--- | :--- |
| 1 | Mettre à jour `docs/licences.md` (Licence Ouverte 2.0 confirmée) | Yasmine | 28 déc. 2026 |
| 2 | Ajouter la source `'RappelConso'` dans `source_donnees` (script d'ingestion) | Ciffedinne | 5 jan. 2027 |
| 3 | Filtrer les motos/scooters sur les 1 937 lignes et ingérer dans `probleme` (`rappel`) + `vehicule_probleme` (sans liaison forcée `composant` en v1) | Ciffedinne | 9 jan. 2027 |
| 4 | Vérifier le volume final ingéré via `v_metriques_sources` et tester avant gel | Yasmine / Ciffedinne | 12 jan. 2027 |
