# 🔐 POC — Attaque par Reconstruction via le Matrix Profile

> **Cours : 8INF917 — Sécurité des données**  
> **Projet pratique 2 — Analyse d'article scientifique + Proof of Concept**  
> **Date de remise : mercredi 15 avril 2026 à 19h00**  
> 

---

## 📋 Table des matières

- [Contexte du projet](#contexte-du-projet)
- [Article étudié](#article-étudié)
- [Limitations identifiées](#limitations-identifiées)
- [Perspective choisie](#perspective-choisie)
- [Description du POC](#description-du-poc)
- [Structure du projet](#structure-du-projet)
- [Installation et dépendances](#installation-et-dépendances)
- [Utilisation](#utilisation)
- [Résultats](#résultats)
- [Références](#références)

---

## 🎯 Contexte du projet

Ce projet s'inscrit dans le cadre du **Projet pratique 2** dont l'objectif est de :

1. **Comprendre** un article scientifique (problème, approche, contributions)
2. **Analyser** ses limitations explicites et implicites
3. **Identifier** une perspective de recherche pertinente
4. **Prototyper** cette perspective sous forme de démonstration concrète (Proof of Concept)

> La démo n'a pas besoin d'être complexe ni optimisée — elle doit illustrer concrètement l'idée choisie.

---

## 📄 Article étudié

**Thème :** Attaques par reconstruction sur le Matrix Profile de séries temporelles

**Problème étudié :** Le Matrix Profile (MP) est une représentation compacte d'une série temporelle largement utilisée pour la détection de motifs, d'anomalies et la fouille de données. La question posée par l'article est : **le MP constitue-t-il une fuite de vie privée ?**

**Approche proposée :** Les auteurs montrent qu'à partir du seul MP (sans accès à la série originale), un attaquant peut reconstruire une approximation fidèle de la série d'origine — compromettant ainsi la confidentialité des données.

**Contributions principales :**
- Démonstration formelle que le MP révèle la structure de la série sous-jacente
- Algorithme de reconstruction par inversion du MP
- Évaluation sur différents types de séries (périodiques, ECG, IoT)

---

## ⚠️ Limitations identifiées

### Limitations explicites (mentionnées par les auteurs)
- La reconstruction est une **approximation** — elle ne retrouve pas la série exacte
- Les performances se dégradent sur les séries **non structurées** (ex. marche aléatoire)
- Le choix de la taille de fenêtre `m` influence fortement la qualité de reconstruction

### Limitations implicites / hypothèses fortes
- L'attaquant connaît `m` (la taille de la fenêtre glissante utilisée)
- Les séries sont supposées stationnaires ou quasi-périodiques
- Aucune mesure de **protection** n'est proposée dans le papier (perturbation du MP, anonymisation, bruit différentiel)
- L'algorithme de reconstruction est coûteux en temps : `O(n × m)` par itération

---

## 💡 Perspective choisie

**Perspective retenue :** Implémenter et évaluer une démonstration pédagogique simplifiée de l'attaque par reconstruction, en comparant deux stratégies algorithmiques différentes sur plusieurs types de séries temporelles représentatives de contextes IoT réels.

**Justification :** Cette perspective est directement issue des travaux des auteurs et permet de valider empiriquement leur claim central — que le MP suffit à deviner la forme de la donnée — tout en explorant les limites pratiques sur des données de nature variée (signal périodique, ECG, capteur IoT).

---

## 🧪 Description du POC

### Qu'est-ce que le Matrix Profile ?

Le **Matrix Profile** associé à une série temporelle `x` de longueur `n` avec fenêtre `m` est un vecteur de taille `n - m + 1` où chaque entrée `MP[i]` contient :
- La **distance z-normalisée** entre la sous-séquence `x[i:i+m]` et son plus proche voisin
- L'**indice** de ce plus proche voisin (Profile Index)

### Pipeline de l'attaque

```
Série originale  ──►  Matrix Profile  ──►  Reconstruction approximative
    (privée)              (partagé)               (par l'attaquant)
         │                                               │
         └──────────────── Comparaison ─────────────────┘
                          (RMSE, visuel)
```

### Algorithme de reconstruction — Agrégation par vote

Pour chaque paire `(i, j)` du Profile Index :
- La sous-séquence à la position `i` ressemble à celle en `j`
- On propage les valeurs de `j` vers les positions de `i` (vote pondéré)
- Moyenne des contributions + ré-alignement d'échelle (mean/std matching)

---

## 📁 Structure du projet

```
poc-matrix-profile/
│
├── poc_mp_reconstruction1.py     # POC principal (agrégation par vote)
├── poc_mp_reconstruction.png     # Figure de résultats générée
├── pyvenv.cfg                    # Configuration de l'environnement virtuel Python
└── README.md                     # Ce fichier
```

---

## ⚙️ Installation et dépendances

### Prérequis

- Python **3.12+**
- pip

### Création de l'environnement virtuel

```bash
python -m venv .venv
```

**Windows :**
```bash
.venv\Scripts\activate
```

**Linux / macOS :**
```bash
source .venv/bin/activate
```

### Installation des dépendances

```bash
pip install stumpy numpy matplotlib
```

| Bibliothèque | Version recommandée | Rôle |
|---|---|---|
| `stumpy` | ≥ 1.12 | Calcul efficace du Matrix Profile (algorithme STOMP) |
| `numpy` | ≥ 1.24 | Calcul numérique, génération de séries synthétiques |
| `matplotlib` | ≥ 3.7 | Visualisation des résultats |

---

## 🚀 Utilisation

```bash
python poc_mp_reconstruction1.py
```

Le script exécute automatiquement 3 expériences et génère `poc_mp_reconstruction.png`.

### Séries testées

| Expérience | Type | Représente |
|---|---|---|
| 1 | Sinusoïde bruitée | Signal périodique simple |
| 2 | Motifs répétitifs (ECG simplifié) | Signal biomédical structuré |
| 3 | Marche aléatoire avec tendance | Données capteur IoT |

### Paramètres configurables

| Paramètre | Description | Valeur par défaut |
|---|---|---|
| `m` | Taille de la fenêtre glissante | `30` |
| `n` | Longueur des séries générées | `300` |
| `SEED` | Graine aléatoire (reproductibilité) | `42` |

---

## 📊 Résultats

### Métriques obtenues

| Expérience | Type de série | RMSE |
|---|---|---|
| 1 | Sinusoïde bruitée | **0.515** |
| 2 | Motifs répétitifs (ECG) | **0.559** |
| 3 | Marche aléatoire (IoT) | **2.764** |

### Interprétation

- **Expériences 1 & 2** — RMSE faible : les séries structurées et périodiques sont bien reconstruites. Le MP capture fidèlement la répétitivité et l'attaque est efficace.
- **Expérience 3** — RMSE élevé : les séries aléatoires sans motifs récurrents sont peu reconstruisibles. Le MP contient moins d'information exploitable.

**Conclusion :** Dans des contextes IoT réels (consommation électrique, ECG, données de capteurs), les séries sont généralement **très structurées**, ce qui les rend particulièrement **vulnérables** à une attaque par reconstruction via le MP.

---

## 📚 Références

- Yeh, C. C. M., et al. (2016). *Matrix Profile I: All Pairs Similarity Joins for Time Series: A Unifying View that Includes Motifs, Discords and Shapelets.* IEEE ICDM.
- `stumpy` — bibliothèque Python pour le Matrix Profile : https://stumpy.readthedocs.io
- Law, S. M. (2019). *STUMPY: A Powerful and Scalable Python Library for Time Series Data Mining.* Journal of Open Source Software.

---


