#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Figure de comparaison des deux cas (deformee amplifiee, |u|, von Mises) a partir de donnees.npz."""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri

MATERIAUX = [("lambda_mu_4.8", r"$\lambda=\mu=4{,}8$"), ("lambda_mu_20", r"$\lambda=\mu=20$")]
AMPLI = 5.0
RESULTATS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "resultats"))


def main():
    chemin = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RESULTATS, "donnees.npz")
    sortie = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RESULTATS, "comparaison.png")
    d = np.load(chemin)
    pts, tri = d["pts"], d["tri"]
    triang0 = mtri.Triangulation(pts[0], pts[1], tri)
    vmax_u = max(np.hypot(d["U_" + n][0::2], d["U_" + n][1::2]).max() for n, _ in MATERIAUX)

    fig, axes = plt.subplots(2, 2, figsize=(10.5, 9.4), constrained_layout=True)
    for j, (nom, titre) in enumerate(MATERIAUX):
        U = d["U_" + nom]
        ux, uy = U[0::2], U[1::2]
        norme = np.hypot(ux, uy)
        x2, y2 = pts[0] + AMPLI * ux, pts[1] + AMPLI * uy
        tdef = mtri.Triangulation(x2, y2, tri)
        ax = axes[0, j]
        m = ax.tripcolor(tdef, norme, shading="gouraud", cmap="viridis", vmin=0, vmax=vmax_u)
        ax.triplot(triang0, color="0.75", lw=0.15)
        ax.triplot(tdef, color="k", lw=0.15)
        ax.plot([0, 10, 10, 0, 0], [0, 0, 10, 10, 0], "r--", lw=0.8, label="configuration initiale")
        ax.set_aspect("equal")
        ax.set_title("%s : deformee x%g, |u| max = %.4f" % (titre, AMPLI, norme.max()))
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), fontsize=8, frameon=False)
        if j == 1:
            fig.colorbar(m, ax=axes[0, :], shrink=0.8, label=r"$|u|$ (échelle commune)")
        ax = axes[1, j]
        vm = d["vm_" + nom]
        mv = ax.tripcolor(triang0, facecolors=vm, cmap="magma")
        ax.set_aspect("equal")
        ax.set_title("%s : von Mises max = %.3f" % (titre, vm.max()))
        fig.colorbar(mv, ax=ax, shrink=0.8, label="von Mises (plan. contraintes)")
    sens = "compression" if float(d["sens"]) > 0 else "traction"
    fig.suptitle("Plaque carrée 10x10, %s horizontale, haut et bas encastrés (P1, GetFEM)" % sens, fontsize=12)
    fig.savefig(sortie, dpi=150)
    print("figure :", sortie)


if __name__ == "__main__":
    main()
