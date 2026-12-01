#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verification independante de GetFEM : assemblage P1 en contraintes planes ecrit a la main
(NumPy + SciPy), sur le meme maillage, puis comparaison avec le deplacement GetFEM.

Lire donnees.npz produit par plaque_elasticite_getfem.py :
    python3 src/verif_numpy.py [resultats/donnees.npz]
"""
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

L = 10.0
MATERIAUX = [("lambda_mu_4.8", 4.8), ("lambda_mu_20", 20.0)]
RESULTATS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "resultats"))



def matrice_D(lam, mu, cp):
    """Matrice constitutive en notation de Voigt (eps_xx, eps_yy, gamma_xy)."""
    l = 2.0 * lam * mu / (lam + 2.0 * mu) if cp else lam
    return np.array([[l + 2 * mu, l, 0.0], [l, l + 2 * mu, 0.0], [0.0, 0.0, mu]])


def resoudre(pts, tri, D, signe):
    nn = pts.shape[1]
    rows, cols, vals = [], [], []
    for t in tri:
        x, y = pts[0, t], pts[1, t]
        aire2 = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        aire = abs(aire2) / 2.0
        # gradients des fonctions de forme P1 (constants)
        b = np.array([y[1] - y[2], y[2] - y[0], y[0] - y[1]]) / aire2
        c = np.array([x[2] - x[1], x[0] - x[2], x[1] - x[0]]) / aire2
        B = np.zeros((3, 6))
        B[0, 0::2] = b
        B[1, 1::2] = c
        B[2, 0::2] = c
        B[2, 1::2] = b
        Ke = aire * B.T @ D @ B
        dofs = np.array([[2 * i, 2 * i + 1] for i in t]).ravel()
        for a in range(6):
            for bb in range(6):
                rows.append(dofs[a]); cols.append(dofs[bb]); vals.append(Ke[a, bb])
    K = sp.csr_matrix((vals, (rows, cols)), shape=(2 * nn, 2 * nn))

    F = np.zeros(2 * nn)
    tol = 1e-9
    for cote, tx in ((0.0, signe), (L, -signe)):
        idx = np.where(np.abs(pts[0] - cote) < tol)[0]
        idx = idx[np.argsort(pts[1, idx])]
        for i, j in zip(idx[:-1], idx[1:]):
            h = pts[1, j] - pts[1, i]
            F[2 * i] += tx * h / 2.0
            F[2 * j] += tx * h / 2.0

    bloques = np.where((np.abs(pts[1]) < tol) | (np.abs(pts[1] - L) < tol))[0]
    fixes = np.concatenate([2 * bloques, 2 * bloques + 1])
    libres = np.setdiff1d(np.arange(2 * nn), fixes)
    U = np.zeros(2 * nn)
    U[libres] = spla.spsolve(K[libres][:, libres].tocsc(), F[libres])
    reaction = K @ U - F
    return U, K, F, reaction, fixes


def main():
    chemin = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RESULTATS, "donnees.npz")
    d = np.load(chemin)
    pts, tri, signe, cp = d["pts"], d["tri"], float(d["sens"]), bool(d["cp"])
    print("noeuds : %d   elements : %d" % (pts.shape[1], tri.shape[0]))
    ok = True
    U_ref = {}
    for nom, v in MATERIAUX:
        U, K, F, R, fixes = resoudre(pts, tri, matrice_D(v, v, cp), signe)
        Ug = d["U_" + nom]
        ecart = np.abs(U - Ug).max()
        sym = abs(K - K.T).max()
        print("\n%s" % nom)
        print("  ecart max GetFEM / NumPy        : %.2e   (max |u| = %.6f)" % (ecart, np.abs(Ug).max()))
        print("  symetrie de K                   : %.2e" % sym)
        print("  somme des charges (x, y)        : %.2e, %.2e" % (F[0::2].sum(), F[1::2].sum()))
        print("  somme des reactions Rx, Ry      : %.2e, %.2e   (equilibre : doit etre ~ 0)" %
              (R[fixes][: len(fixes) // 2].sum(), R[fixes][len(fixes) // 2:].sum()))
        gauche = np.where(np.abs(pts[0]) < 1e-9)[0]
        print("  u_x moyen bord gauche           : %+.5f  (signe = %s)" % (
            Ug[2 * gauche].mean(), "vers la plaque" if Ug[2 * gauche].mean() * signe > 0 else "vers l'exterieur"))
        ok &= ecart < 1e-9
        U_ref[nom] = U
    r = np.abs(U_ref["lambda_mu_20"]).max() / np.abs(U_ref["lambda_mu_4.8"]).max()
    print("\nrapport max|u| (20 / 4.8) = %.6f   attendu 0.240000" % r)
    print("VERIFICATION", "REUSSIE" if ok and abs(r - 0.24) < 1e-9 else "ECHEC")


if __name__ == "__main__":
    main()
