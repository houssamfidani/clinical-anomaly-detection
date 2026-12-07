# Détection d’anomalies cliniques

![Des données des experts au rapport de contrôle des données du LLM](approche.svg)

- **Années.** Signaler une année invalide ou hors des bornes observées chez les experts.
- **Catégories.** Signaler une catégorie absente des données expertes.
- **Champs obligatoires.** Signaler une valeur manquante.
- **Chronologie.** Pour chaque patient, vérifier l’ordre des événements : naissance, diagnostic, traitement. Deux événements peuvent avoir lieu la même année.

À la première ligne, le traitement date de 2001 et le diagnostic de 2020. La chronologie déclenche cette alerte.

| row | variable | value | reason |
| --- | --- | --- | --- |
| 1 | date de traitement 1 | 2001 | Inconsistent: before date de diagnostic |

## Utilisation

Lancer `python -m pip install -r requirements.txt`.
Placer les deux CSV à la racine du projet. Garder les noms de colonnes du sujet.

```python
from detector import find_anomalies, read_table

expert = read_table("expert.csv")
extrait = read_table("extracted.csv")
rapport = find_anomalies(expert, extrait)
rapport.to_csv("findings.csv", index=False, mode="x")
```

Lancer les tests avec `python -m pytest -q`.

## Idées d’amélioration

- Faire vérifier un échantillon de cellules avec et sans alerte par un expert.
- Sur une grande cohorte, tester un seuil bas au 1er percentile et un seuil haut au 99e percentile pour limiter l’influence des valeurs extrêmes dans les données des experts.
- Regrouper les variantes d’écriture d’une même catégorie avec un expert.
