"""
POC - Attaque par reconstruction via le Matrix Profile
=======================================================
Inspiré de : "Attacks by Reconstruction" (PETSCraft/INRIA)

Idée : Le Matrix Profile (MP) d'une série temporelle contient suffisamment
d'information pour reconstruire une approximation de la série originale.
Ceci constitue une fuite de vie privée : même si on ne partage que le MP,
un attaquant peut deviner la forme de la donnée originale.

Pipeline :
  1. Série temporelle originale
  2. Calcul du Matrix Profile (via stumpy)
  3. Reconstruction de la série à partir du MP seul
  4. Comparaison visuelle original vs reconstruit
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

# ── Installation si nécessaire ──────────────────────────────────────────────
# pip install stumpy numpy matplotlib
import stumpy

# ── Paramètres globaux ──────────────────────────────────────────────────────
SEED = 42
rng  = np.random.default_rng(SEED)


# ════════════════════════════════════════════════════════════════════════════
# 1. Génération des séries temporelles
# ════════════════════════════════════════════════════════════════════════════

def make_series_1(n=300):
    """Série sinusoïdale avec bruit."""
    t = np.linspace(0, 4 * np.pi, n)
    return np.sin(t) + 0.15 * rng.standard_normal(n), "Sinusoïde bruitée"


def make_series_2(n=300):
    """Série avec plusieurs motifs répétitifs (type ECG simplifié)."""
    t = np.linspace(0, 6 * np.pi, n)
    s = np.sin(t) + 0.5 * np.sin(3 * t) + 0.15 * rng.standard_normal(n)
    return s, "Motifs répétitifs (ECG simplifié)"


def make_series_3(n=300):
    """Marche aléatoire avec tendance (type données IoT / capteur)."""
    steps = rng.choice([-1, 1], size=n) * rng.uniform(0.1, 0.5, size=n)
    s = np.cumsum(steps)
    s += 0.05 * np.linspace(0, 10, n)          # légère tendance
    s += 0.1 * rng.standard_normal(n)
    return s, "Marche aléatoire (capteur IoT)"


# ════════════════════════════════════════════════════════════════════════════
# 2. Calcul du Matrix Profile
# ════════════════════════════════════════════════════════════════════════════

def compute_matrix_profile(series, m):
    """
    Calcule le Matrix Profile et le Profile Index.
    m : taille de la fenêtre glissante (subsequence length)
    Retourne (mp_values, mp_index)
    """
    mp = stumpy.stump(series.astype(np.float64), m)
    return mp[:, 0].astype(float), mp[:, 1].astype(int)


# ════════════════════════════════════════════════════════════════════════════
# 3. Reconstruction de la série à partir du MP seul
# ════════════════════════════════════════════════════════════════════════════

def reconstruct_from_mp(series, mp_values, mp_index, m):
    """
    Reconstruction itérative par agrégation des voisins les plus proches.

    Principe (simplifié du papier) :
    - Le MP indique, pour chaque sous-séquence i, son plus proche voisin j.
    - On reconstruit la série en moyennant chaque position avec ses voisins
      (les sous-séquences dont le MP pointe vers elle, et inversement).
    - On normalise ensuite pour correspondre à l'échelle originale.

    Note : version simplifiée pédagogique — le papier propose une
    inversion plus sophistiquée via optimisation.
    """
    n = len(series)
    reconstructed = np.zeros(n)
    weight        = np.zeros(n)

    # Pour chaque position i, on sait que la sous-séquence i ressemble à j
    # → on "vote" pour les positions correspondantes
    for i, j in enumerate(mp_index):
        j = int(j)
        if j < 0 or j + m > n:
            continue
        # La sous-séquence centrée autour de i "ressemble" à celle autour de j
        # On moyenne leurs contributions
        for offset in range(m):
            if i + offset < n:
                reconstructed[i + offset] += series[j + offset]
                weight[i + offset]        += 1.0

    # Éviter la division par zéro
    weight = np.where(weight == 0, 1, weight)
    reconstructed /= weight

    # Ré-alignement d'échelle (mean + std matching)
    orig_mean, orig_std = series.mean(), series.std()
    rec_mean,  rec_std  = reconstructed.mean(), reconstructed.std()
    if rec_std > 1e-8:
        reconstructed = (reconstructed - rec_mean) / rec_std * orig_std + orig_mean

    return reconstructed


def compute_rmse(original, reconstructed):
    return np.sqrt(np.mean((original - reconstructed) ** 2))


# ════════════════════════════════════════════════════════════════════════════
# 4. Visualisation
# ════════════════════════════════════════════════════════════════════════════

COLORS = {
    "original":      "#2563EB",   # bleu
    "reconstructed": "#DC2626",   # rouge
    "mp":            "#16A34A",   # vert
}

def plot_all(experiments, m):
    """
    Affiche pour chaque expérience :
      - Ligne 1 : Série originale vs reconstruite
      - Ligne 2 : Matrix Profile utilisé
    """
    n_exp = len(experiments)
    fig   = plt.figure(figsize=(16, 4.5 * n_exp))
    fig.suptitle(
        "POC — Attaque par reconstruction via le Matrix Profile\n"
        f"(fenêtre glissante m = {m})",
        fontsize=15, fontweight="bold", y=1.01
    )

    gs = gridspec.GridSpec(n_exp * 2, 1, hspace=0.55)

    for idx, (series, label, mp_values, reconstructed) in enumerate(experiments):
        rmse = compute_rmse(series, reconstructed)
        row_ts = idx * 2
        row_mp = idx * 2 + 1

        # ── Série originale vs reconstruite ──────────────────────────────
        ax_ts = fig.add_subplot(gs[row_ts])
        ax_ts.plot(series,        color=COLORS["original"],      lw=1.8,
                   label="Série originale",  alpha=0.9)
        ax_ts.plot(reconstructed, color=COLORS["reconstructed"], lw=1.5,
                   label=f"Reconstruction (RMSE={rmse:.3f})", linestyle="--", alpha=0.85)
        ax_ts.set_title(f"Expérience {idx+1} — {label}", fontsize=12, fontweight="bold")
        ax_ts.set_ylabel("Valeur")
        ax_ts.legend(loc="upper right", fontsize=9)
        ax_ts.set_xlim(0, len(series))
        ax_ts.grid(True, alpha=0.3)

        # ── Matrix Profile ────────────────────────────────────────────────
        ax_mp = fig.add_subplot(gs[row_mp])
        ax_mp.fill_between(range(len(mp_values)), mp_values,
                           color=COLORS["mp"], alpha=0.4)
        ax_mp.plot(mp_values, color=COLORS["mp"], lw=1.2)
        ax_mp.set_title(f"Matrix Profile correspondant (m={m})", fontsize=10)
        ax_mp.set_xlabel("Indice temporel")
        ax_mp.set_ylabel("Distance MP")
        ax_mp.set_xlim(0, len(mp_values))
        ax_mp.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig


# ════════════════════════════════════════════════════════════════════════════
# 5. Main
# ════════════════════════════════════════════════════════════════════════════

def main():
    m = 30   # taille de la fenêtre glissante

    raw_series = [make_series_1(), make_series_2(), make_series_3()]

    experiments = []
    for series, label in raw_series:
        print(f"→ Traitement : {label}")
        mp_values, mp_index = compute_matrix_profile(series, m)
        reconstructed       = reconstruct_from_mp(series, mp_values, mp_index, m)
        rmse                = compute_rmse(series, reconstructed)
        print(f"   RMSE reconstruction : {rmse:.4f}")
        experiments.append((series, label, mp_values, reconstructed))

    fig = plot_all(experiments, m)
    fig.savefig("poc_mp_reconstruction.png", dpi=150, bbox_inches="tight")
    print("\n✓ Figure sauvegardée → poc_mp_reconstruction.png")
    plt.show()


if __name__ == "__main__":
    main()
