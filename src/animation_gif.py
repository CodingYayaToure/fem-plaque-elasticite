#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Animation GIF : application progressive de la charge sur la plaque, pour les deux materiaux.

Le probleme est lineaire, donc le deplacement au facteur de charge t (0 -> 1) vaut t * U.
Les deux panneaux utilisent la meme amplification et la meme echelle de couleur : la plaque
lambda = mu = 20 reste visiblement 4,17 fois moins deformee que la plaque lambda = mu = 4,8.

Utilisation :
    python3 src/animation_gif.py [resultats/donnees.npz] [resultats/animation.gif]
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from PIL import Image

MATERIAUX = [("lambda_mu_4.8", r"$\lambda=\mu=4{,}8$"), ("lambda_mu_20", r"$\lambda=\mu=20$")]
AMPLI = 5.0            # amplification de la deformee
RESULTATS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "resultats"))
LONG_FLECHE = 1.8      # longueur maximale des fleches de charge
N_MONTEE = 22          # images pour passer de t = 0 a t = 1
LONGUEUR = 10.0


def facteurs_de_charge():
    montee = np.linspace(0.0, 1.0, N_MONTEE)
    # boucle aller-retour qui commence a pleine charge : la premiere image visible est la plaque deformee
    return np.concatenate([montee[::-1], montee[1:-1]])


def durees(ts):
    d = [70] * len(ts)
    d[int(np.argmin(ts))] = 600                        # pause sur la plaque au repos
    d[int(np.argmax(ts))] = 1000                       # pause a pleine charge (premiere image)
    return d


def dessiner_panneau(ax, pts, tri, U, t, titre, vmax, signe, xlim):
    ux, uy = U[0::2] * t, U[1::2] * t
    norme = np.hypot(ux, uy)
    x2, y2 = pts[0] + AMPLI * ux, pts[1] + AMPLI * uy
    tdef = mtri.Triangulation(x2, y2, tri)
    ax.clear()
    ax.tripcolor(tdef, norme, shading="gouraud", cmap="viridis", vmin=0.0, vmax=vmax)
    ax.triplot(tdef, color="k", lw=0.12, alpha=0.5)
    ax.plot([0, LONGUEUR, LONGUEUR, 0, 0], [0, 0, LONGUEUR, LONGUEUR, 0], "r--", lw=0.8)
    # fleches de charge : la pointe suit le bord deforme (signe > 0 : compression)
    for cote, direction in ((0.0, -1.0), (LONGUEUR, 1.0)):
        idx = np.where(np.abs(pts[0] - cote) < 1e-9)[0]
        idx = idx[np.argsort(pts[1, idx])]
        for yk in np.linspace(0.8, LONGUEUR - 0.8, 7):
            xb = np.interp(yk, y2[idx], x2[idx])
            base = xb + 0.12 * direction
            loin = base + direction * LONG_FLECHE * t
            tete, queue = (base, loin) if signe > 0 else (loin, base)
            if LONG_FLECHE * t > 0.05:
                ax.annotate("", xy=(tete, yk), xytext=(queue, yk),
                            arrowprops=dict(arrowstyle="-|>", color="crimson", lw=2.0, shrinkA=0, shrinkB=0, mutation_scale=14))
    ax.set_xlim(*xlim)
    ax.set_ylim(-0.8, LONGUEUR + 0.8)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("%s   |u| max = %.4f" % (titre, norme.max()), fontsize=11)


def main():
    entree = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RESULTATS, "donnees.npz")
    sortie = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RESULTATS, "animation.gif")
    d = np.load(entree)
    pts, tri, signe = d["pts"], d["tri"], float(d["sens"])
    Us = [d["U_" + nom] for nom, _ in MATERIAUX]
    vmax = np.hypot(Us[0][0::2], Us[0][1::2]).max()
    sortant = AMPLI * max(np.abs(U[0::2]).max() for U in Us) if signe < 0 else 0.0
    marge = LONG_FLECHE + 0.6 + sortant
    xlim = (-marge, LONGUEUR + marge)

    fig, axes = plt.subplots(1, 2, figsize=(9.6, 5.0), dpi=72)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.17, wspace=0.03)
    sm = matplotlib.cm.ScalarMappable(norm=matplotlib.colors.Normalize(0.0, vmax), cmap="viridis")
    cax = fig.add_axes([0.30, 0.095, 0.40, 0.025])
    fig.colorbar(sm, cax=cax, orientation="horizontal").set_label(
        r"$|u|$ (même échelle pour les deux plaques)", fontsize=9)
    sens = "compression" if signe > 0 else "traction"

    ts = facteurs_de_charge()
    images = []
    for t in ts:
        for ax, (nom, titre), U in zip(axes, MATERIAUX, Us):
            dessiner_panneau(ax, pts, tri, U, t, titre, vmax, signe, xlim)
        fig.suptitle("Plaque 10x10, %s horizontale, haut et bas encastres   |   facteur de charge t = %.2f   "
                     "(deformee x%g)" % (sens, t, AMPLI), fontsize=11)
        fig.canvas.draw()
        images.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()))
    plt.close(fig)

    # palette commune a toutes les images : pas de scintillement entre les images
    reference = images[int(np.argmax(ts))].quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    cadres = [im.quantize(palette=reference, dither=Image.Dither.NONE) for im in images]
    cadres[0].save(sortie, save_all=True, append_images=cadres[1:], duration=durees(ts), loop=0, optimize=True)
    print("animation : %s  (%d images, %.2f Mo)" % (sortie, len(cadres), __import__("os").path.getsize(sortie) / 1e6))


if __name__ == "__main__":
    main()
