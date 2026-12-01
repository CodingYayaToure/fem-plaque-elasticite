#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TP FEM IV : elasticite lineaire 2D, contraintes planes, elements finis P1 (GetFEM).

Plaque carree [0,10] x [0,10], materiau homogene isotrope.
  - haut et bas   : Dirichlet  u_x = u_y = 0
  - gauche, droite: traction uniforme de module 1, horizontale, dirigee vers la plaque
                    (compression, comme les fleches du schema de l'enonce)
  - deux materiaux: lambda = mu = 4.8  puis  lambda = mu = 20

Objectifs de l'enonce :
  0. afficher le nombre de noeuds et d'elements
  1. calculer le champ de deplacement u(x, y)
  2. exporter au format VTU pour ParaView (deformee, comparaison des deux cas)

Utilisation :
    python3 src/plaque_elasticite_getfem.py                 # maillage 40 x 40
    python3 src/plaque_elasticite_getfem.py --n 20          # maillage plus grossier
    python3 src/plaque_elasticite_getfem.py --sens traction # charge de traction (fleches inversees)
    python3 src/plaque_elasticite_getfem.py --sans-correction-cp
                                                        # lambda, mu utilises tels quels (sans lambda*)
"""
import argparse
import os

import numpy as np
import getfem as gf

RESULTATS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "resultats"))

LONGUEUR = 10.0
GAUCHE, DROITE, BAS, HAUT = 1, 2, 3, 4
MATERIAUX = [("lambda_mu_4.8", 4.8), ("lambda_mu_20", 20.0)]


def lame_contraintes_planes(lam, mu):
    """Coefficient de Lame effectif en contraintes planes : lambda* = 2 lambda mu / (lambda + 2 mu)."""
    return 2.0 * lam * mu / (lam + 2.0 * mu)


def construire_maillage(n):
    """Maillage triangulaire regulier de [0,L]^2 : n x n carres, chacun coupe en 2 triangles P1."""
    x = np.linspace(0.0, LONGUEUR, n + 1)
    maillage = gf.Mesh("regular simplices", x, x)
    maillage.set_region(GAUCHE, maillage.outer_faces_with_direction(v=[-1.0, 0.0], angle=0.01))
    maillage.set_region(DROITE, maillage.outer_faces_with_direction(v=[1.0, 0.0], angle=0.01))
    maillage.set_region(BAS, maillage.outer_faces_with_direction(v=[0.0, -1.0], angle=0.01))
    maillage.set_region(HAUT, maillage.outer_faces_with_direction(v=[0.0, 1.0], angle=0.01))
    return maillage


def resoudre(maillage, mim, mfu, lam, mu, signe, correction_cp):
    """Assemble et resout le probleme d'elasticite ; renvoie le deplacement et le modele."""
    lam_eff = lame_contraintes_planes(lam, mu) if correction_cp else lam
    md = gf.Model("real")
    md.add_fem_variable("u", mfu)
    md.add_initialized_data("lambda", lam_eff)
    md.add_initialized_data("mu", mu)
    # forme bilineaire : int lambda div(u) div(v) + 2 mu eps(u):eps(v)
    md.add_linear_generic_assembly_brick(
        mim, "lambda*Div_u*Div_Test_u + mu*(Grad_u+Grad_u'):Grad_Test_u")
    # Dirichlet homogene sur le haut et le bas (les deux composantes)
    md.add_Dirichlet_condition_with_simplification("u", BAS)
    md.add_Dirichlet_condition_with_simplification("u", HAUT)
    # traction uniforme de module 1 sur les cotes gauche et droit
    md.add_initialized_data("tG", [signe * 1.0, 0.0])
    md.add_initialized_data("tD", [-signe * 1.0, 0.0])
    md.add_source_term_brick(mim, "u", "tG", GAUCHE)
    md.add_source_term_brick(mim, "u", "tD", DROITE)
    md.solve()
    return md.variable("u"), md, lam_eff


def contraintes_cp(md, mf0, lam_eff, mu):
    """Contraintes planes par element (P1 : deformation constante) et von Mises."""
    exx = np.asarray(md.interpolation("Grad_u(1,1)", mf0))
    eyy = np.asarray(md.interpolation("Grad_u(2,2)", mf0))
    exy = np.asarray(md.interpolation("0.5*(Grad_u(1,2)+Grad_u(2,1))", mf0))
    sxx = (lam_eff + 2.0 * mu) * exx + lam_eff * eyy
    syy = lam_eff * exx + (lam_eff + 2.0 * mu) * eyy
    sxy = 2.0 * mu * exy
    vm = np.sqrt(sxx ** 2 - sxx * syy + syy ** 2 + 3.0 * sxy ** 2)
    return sxx, syy, sxy, vm


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=40, help="nombre de carres par cote (defaut 40)")
    ap.add_argument("--sens", choices=["compression", "traction"], default="compression",
                    help="sens de la charge sur les cotes gauche et droit (defaut : compression)")
    ap.add_argument("--sans-correction-cp", action="store_true",
                    help="ne pas remplacer lambda par lambda* (contraintes planes)")
    ap.add_argument("--sortie", default=RESULTATS, help="dossier de sortie (defaut : resultats/ a la racine du depot)")
    args = ap.parse_args()

    gf.util_trace_level(0)                         # pas de messages "Trace" de GetFEM
    gf.util_warning_level(1)
    os.makedirs(args.sortie, exist_ok=True)
    signe = 1.0 if args.sens == "compression" else -1.0
    correction_cp = not args.sans_correction_cp

    # ---- objectif 0 : maillage, noeuds et elements ----
    maillage = construire_maillage(args.n)
    print("=== Maillage ===")
    print("Nombre de noeuds   :", maillage.nbpts())
    print("Nombre d'elements  :", maillage.nbcvs())

    mfu = gf.MeshFem(maillage, 2)
    mfu.set_classical_fem(1)                       # P1 vectoriel
    mfs = gf.MeshFem(maillage, 1)
    mfs.set_classical_fem(1)                       # P1 scalaire (|u|)
    mf0 = gf.MeshFem(maillage, 1)
    mf0.set_classical_discontinuous_fem(0)         # P0 (une valeur par element)
    mim = gf.MeshIm(maillage, gf.Integ("IM_TRIANGLE(4)"))
    print("Degres de liberte  :", mfu.nbdof(), "(2 par noeud)")
    print("Plan : %s, charge : %s" % ("contraintes planes" + (" (lambda*)" if correction_cp else " (lambda brut)"),
                                      args.sens))

    resultats = {}
    for nom, valeur in MATERIAUX:
        lam = mu = valeur
        U, md, lam_eff = resoudre(maillage, mim, mfu, lam, mu, signe, correction_cp)
        Ux, Uy = U[0::2], U[1::2]
        norme = np.hypot(Ux, Uy)
        sxx, syy, sxy, vm = contraintes_cp(md, mf0, lam_eff, mu)
        fichier = os.path.join(args.sortie, "plaque_%s.vtu" % nom)
        # ---- objectif 2 : export VTU (Warp By Vector sur "Displacement" dans ParaView) ----
        mfu.export_to_vtu(fichier, mfu, U, "Displacement",
                          mfs, norme, "Displacement_magnitude",
                          mf0, vm, "von_Mises", mf0, sxx, "sigma_xx")
        # ---- objectif 1 : champ de deplacement ----
        E = mu * (3.0 * lam + 2.0 * mu) / (lam + mu)
        nu = lam / (2.0 * (lam + mu))
        print("\n=== lambda = mu = %g  (E = %.3f, nu = %.3f, lambda* = %.4f) ===" % (valeur, E, nu, lam_eff))
        print("max |u|   = %.6f" % norme.max())
        print("max |u_x| = %.6f   max |u_y| = %.6f" % (np.abs(Ux).max(), np.abs(Uy).max()))
        print("max von Mises = %.5f   sigma_xx moyen = %.5f" % (vm.max(), sxx.mean()))
        print("fichier VTU :", fichier)
        resultats[nom] = dict(U=np.asarray(U), vm=vm, sxx=sxx, syy=syy, sxy=sxy)

    a, b = (resultats[n]["U"] for n, _ in MATERIAUX)
    print("\n=== Comparaison des deux cas ===")
    print("max|u|(20) / max|u|(4.8) = %.6f   (attendu 4.8/20 = %.6f)" % (np.abs(b).max() / np.abs(a).max(), 4.8 / 20.0))
    print("ecart max sur les contraintes (von Mises) : %.2e" %
          np.abs(resultats[MATERIAUX[0][0]]["vm"] - resultats[MATERIAUX[1][0]]["vm"]).max())

    # donnees pour la verification independante et la figure
    pts = np.asarray(mfs.basic_dof_nodes())
    tri = np.array([mfs.basic_dof_from_cv(int(c)) for c in maillage.cvid()])
    np.savez(os.path.join(args.sortie, "donnees.npz"), pts=pts, tri=tri, sens=signe,
             cp=correction_cp, n=args.n,
             **{"U_" + n: resultats[n]["U"] for n, _ in MATERIAUX},
             **{"vm_" + n: resultats[n]["vm"] for n, _ in MATERIAUX})


if __name__ == "__main__":
    main()
