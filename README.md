# Plaque en élasticité plane : éléments finis P1 avec GetFEM et ParaView

![GetFEM](https://img.shields.io/badge/GetFEM-5.6-1f6feb)
![ParaView](https://img.shields.io/badge/ParaView-5.11%20et%206.2-1f6feb)
![Python](https://img.shields.io/badge/python-test%C3%A9%20avec%203.13-3776ab)
![Make](https://img.shields.io/badge/automatisation-GNU%20Make-555555)
![Licence](https://img.shields.io/badge/licence-MIT-2ea043)

**Résolution par éléments finis P1 d'une plaque carrée en contraintes planes pour deux matériaux, avec vérification indépendante en NumPy, comparaison, animation, et visualisation ou export automatisés dans ParaView.**

<p align="center">
  <img src="resultats/animation.gif" alt="Mise en charge progressive des deux plaques" width="720">
</p>

*Mise en charge progressive (déformée amplifiée ×5, échelle de couleur commune). À gauche λ = μ = 4,8, à droite λ = μ = 20 : même forme déformée, amplitude 4,17 fois plus faible.*

## Sommaire

[Présentation](#présentation) · [Démarrage rapide](#démarrage-rapide) · [Problème étudié](#problème-étudié) · [Modèle mathématique](#modèle-mathématique) · [Résultats](#résultats) · [Vérification](#vérification) · [ParaView](#paraview) · [Cibles du Makefile](#cibles-du-makefile) · [Options du script de calcul](#options-du-script-de-calcul) · [Limites](#limites) · [Structure du dépôt](#structure-du-dépôt) · [Références](#références) · [Contexte](#contexte) · [Licence](#licence)

## Présentation

Ce dépôt contient la résolution du TP « Finite Element Method IV » (élasticité linéaire 2D, contraintes planes). Une plaque carrée $[0,10]^2$ est encastrée en haut et en bas et chargée horizontalement sur ses côtés gauche et droit. Deux matériaux sont comparés : $\lambda=\mu=4{,}8$ puis $\lambda=\mu=20$.

Le programme affiche le nombre de nœuds et d'éléments, calcule le champ de déplacement $u(x,y)$, exporte les résultats au format VTU pour ParaView et compare les deux cas. Un `Makefile` enchaîne tout, de la création de l'environnement virtuel jusqu'à l'ouverture des résultats dans ParaView.

### Architecture

```mermaid
flowchart LR
    A["plaque_elasticite_getfem.py<br/>GetFEM, éléments P1"] --> B[("resultats/*.vtu")]
    A --> C[("resultats/donnees.npz")]
    C --> D["verif_numpy.py<br/>assemblage indépendant"]
    C --> E["figure_comparaison.py<br/>animation_gif.py"]
    B --> F["ouvrir_paraview.py"]
    F --> G["ParaView<br/>vue interactive"]
    F --> H["pvbatch<br/>PNG, état, images"]
    H --> I["assembler_gif.py<br/>animation ParaView"]
```

| Étape | Fichiers | Rôle |
|---|---|---|
| Calcul | `plaque_elasticite_getfem.py` | Maillage, assemblage, résolution pour les deux matériaux, contraintes, export VTU et `donnees.npz` |
| Vérification | `verif_numpy.py` | Réassemble le même problème avec NumPy et SciPy et le compare à GetFEM |
| Figures | `figure_comparaison.py`, `animation_gif.py` | Figure de comparaison 2×2 et animation de la mise en charge (matplotlib, Pillow) |
| ParaView | `ouvrir_paraview.py`, `assembler_gif.py` | Scène ParaView, export des images, de l'état et de l'animation |
| Automatisation | `Makefile`, `requirements.txt` | Environnement virtuel, paquets et enchaînement complet |

> **Ce que ce dépôt n'est pas.** Ce n'est pas un solveur général : la géométrie (carré 10×10), les conditions aux limites et les deux matériaux sont ceux de l'énoncé, l'élément est uniquement P1, et aucune solution analytique de référence n'est comparée. Les [limites](#limites) sont détaillées plus bas.

## Démarrage rapide

Prérequis : GNU Make, Python 3 avec le module `venv`, et ParaView pour les cibles qui l'utilisent (facultatif). GetFEM est installé automatiquement dans l'environnement virtuel (paquet `getfem`).

Depuis la racine du dépôt :

```bash
make help          # liste des cibles
make all           # environnement, paquets, calcul, vérification, figure, animation
make paraview      # ouvre ParaView avec les deux plaques déformées et colorées
```

`make all` produit dans `resultats/` les fichiers VTU, `donnees.npz`, `comparaison.png` et `animation.gif`. Les premières lignes de sortie du calcul :

```text
=== Maillage ===
Nombre de noeuds   : 1681
Nombre d'elements  : 3200
Degres de liberte  : 3362 (2 par noeud)
Plan : contraintes planes (lambda*), charge : compression
```

Sans `make`, les mêmes étapes s'exécutent à la main :

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python plaque_elasticite_getfem.py --n 40
python verif_numpy.py resultats/donnees.npz
python figure_comparaison.py resultats/donnees.npz resultats/comparaison.png
python animation_gif.py resultats/donnees.npz resultats/animation.gif
```

> **Dépannage**
> - GetFEM déjà installé sur la machine : `make distclean` puis `make install SYSTEM_SITE=1` réutilise l'installation existante dans l'environnement virtuel.
> - ParaView hors du `PATH` : `make paraview PARAVIEW=/chemin/vers/paraview`.
> - Le message `qt.qpa.plugin: Could not find the Qt platform plugin "wayland"` est sans conséquence : ParaView bascule sur X11.
> - L'export (`make paraview-export`) échoue avec une erreur d'affichage : installer `xvfb` puis `make paraview-export PVBATCH="xvfb-run -a pvbatch"`.

## Problème étudié

| Élément | Valeur |
|---|---|
| Domaine | carré $[0,10]\times[0,10]$, épaisseur unité |
| Haut et bas | Dirichlet homogène : $u_x=u_y=0$ |
| Gauche et droite | traction uniforme de module 1, horizontale, dirigée vers la plaque (compression, d'après les flèches du schéma de l'énoncé) |
| Hypothèse | contraintes planes |
| Maillage par défaut | 40 × 40 carrés coupés en 2 triangles : 1681 nœuds, 3200 éléments, 3362 degrés de liberté |

| Cas | λ = μ | E | ν | λ\* (contraintes planes) |
|---|---|---|---|---|
| 1 | 4,8 | 12 | 0,25 | 3,2 |
| 2 | 20 | 50 | 0,25 | 13,3333 |

L'option `--sens traction` inverse le sens de la charge. L'option `--sans-correction-cp` utilise $\lambda$ tel quel au lieu de $\lambda^{\ast}$ (voir [Limites](#limites)).

## Modèle mathématique

### 1. Contraintes planes

La loi de Hooke isotrope s'écrit $\sigma=\lambda\,\mathrm{tr}(\varepsilon)\,I+2\mu\,\varepsilon$ avec $\varepsilon(u)=\tfrac12(\nabla u+\nabla u^{\top})$. Pour une plaque mince chargée dans son plan, $\sigma_{zz}=\sigma_{xz}=\sigma_{yz}=0$. L'annulation de $\sigma_{zz}$ donne $\varepsilon_{zz}=-\frac{\lambda}{\lambda+2\mu}(\varepsilon_{xx}+\varepsilon_{yy})$. En éliminant $\varepsilon_{zz}$, on retrouve la même loi en 2D avec un coefficient de Lamé modifié :

$$\lambda^{\ast}=\frac{2\lambda\mu}{\lambda+2\mu}.$$

En notation de Voigt, avec le cisaillement d'ingénieur $\gamma_{xy}=2\varepsilon_{xy}$ :

$$
\begin{pmatrix}\sigma_{xx}\\ \sigma_{yy}\\ \sigma_{xy}\end{pmatrix}
=\underbrace{\begin{pmatrix}\lambda^{\ast}+2\mu&\lambda^{\ast}&0\\ \lambda^{\ast}&\lambda^{\ast}+2\mu&0\\ 0&0&\mu\end{pmatrix}}_{D}
\begin{pmatrix}\varepsilon_{xx}\\ \varepsilon_{yy}\\ \gamma_{xy}\end{pmatrix}.
$$

Les modules d'Young et de Poisson associés sont $E=\mu\,\frac{3\lambda+2\mu}{\lambda+\mu}$ et $\nu=\frac{\lambda}{2(\lambda+\mu)}$. Pour $\lambda=\mu$, $E=\tfrac52\mu$ et $\nu=\tfrac14$.

### 2. Problème aux limites

$$
-\operatorname{div}\sigma(u)=0\ \text{dans }\Omega=\,]0,10[^2,\qquad
u=0\ \text{sur }\Gamma_D,\qquad
\sigma(u)\,n=t\ \text{sur }\Gamma_N,
$$

où $\Gamma_D$ est la réunion du haut et du bas, $\Gamma_N$ celle des côtés gauche et droit, avec $t=(+1,0)$ à gauche et $t=(-1,0)$ à droite.

### 3. Formulation faible

Soit $V=\{v\in H^1(\Omega)^2,\ v=0\ \text{sur }\Gamma_D\}$. On cherche $u\in V$ tel que, pour tout $v\in V$,

$$
\underbrace{\int_\Omega \lambda^{\ast}\,\operatorname{div}u\,\operatorname{div}v+2\mu\,\varepsilon(u):\varepsilon(v)\,dx}_{a(u,v)}
=\underbrace{\int_{\Gamma_N} t\cdot v\,ds}_{\ell(v)}.
$$

- La condition de Dirichlet est **essentielle** : elle est imposée à l'espace $V$.
- La condition de Neumann est **naturelle** : elle n'apparaît que dans le second membre $\ell$.
- L'inégalité de Korn, avec Dirichlet sur une partie du bord de mesure non nulle, rend $a$ coercive : la matrice est symétrique définie positive.

Dans le code, $a(u,v)$ correspond à la chaîne d'assemblage `lambda*Div_u*Div_Test_u + mu*(Grad_u+Grad_u'):Grad_Test_u`, car $(\nabla u+\nabla u^{\top}):\nabla v=2\,\varepsilon(u):\varepsilon(v)$.

### 4. Discrétisation P1

Sur un triangle, $u_h$ est affine, donc $\varepsilon=B_e\,u_e$ est constante par élément :

$$K_e=e\,A_e\,B_e^{\top}D\,B_e,\qquad K=\sum_e L_e^{\top}K_eL_e,\qquad KU=F,$$

avec $A_e$ l'aire de l'élément, $e=1$ l'épaisseur et $L_e$ l'opérateur de localisation. Le maillage est constitué de $n\times n$ carrés coupés chacun en deux triangles : $(n+1)^2$ nœuds et $2n^2$ éléments. Pour la traction, une arête de longueur $h$ envoie $t\,h/2$ à chacune de ses extrémités, ce qui donne une résultante de 10 par côté. Les degrés de liberté de Dirichlet sont éliminés du système.

### 5. Post-traitement

La déformation étant constante par élément, les contraintes le sont aussi (champ P0) :

$$\sigma_{xx}=(\lambda^{\ast}+2\mu)\varepsilon_{xx}+\lambda^{\ast}\varepsilon_{yy},\quad
\sigma_{yy}=\lambda^{\ast}\varepsilon_{xx}+(\lambda^{\ast}+2\mu)\varepsilon_{yy},\quad
\sigma_{xy}=2\mu\,\varepsilon_{xy},$$

$$\sigma_{vm}=\sqrt{\sigma_{xx}^2-\sigma_{xx}\sigma_{yy}+\sigma_{yy}^2+3\sigma_{xy}^2}.$$

Dans les fichiers VTU, les champs par élément sont exportés avec des valeurs aux nœuds qui sont des moyennes pondérées par les aires des éléments adjacents.

### 6. Propriété d'échelle

Si $(\lambda,\mu)\to\alpha(\lambda,\mu)$, alors $\lambda^{\ast}\to\alpha\lambda^{\ast}$, donc $K\to\alpha K$ alors que $F$ ne change pas. Ainsi $u\to u/\alpha$ et les contraintes sont inchangées. Avec $\alpha=20/4{,}8$ :

$$u_{20}=\frac{4{,}8}{20}\,u_{4{,}8}=0{,}24\,u_{4{,}8},\qquad \sigma_{20}=\sigma_{4{,}8}.$$

Les deux matériaux ont le même $\nu=\tfrac14$ : la comparaison est un simple changement d'échelle, sans nouvelle physique. Les résultats numériques le confirment (voir ci-dessous).

## Résultats

Maillage 40 × 40, contraintes planes, compression :

| Grandeur | λ = μ = 4,8 | λ = μ = 20 |
|---|---|---|
| Déplacement maximal | 0,379241 | 0,091018 |
| Déplacement horizontal maximal | 0,379241 | 0,091018 |
| Déplacement vertical maximal | 0,072658 | 0,017438 |
| Von Mises maximal (par élément) | 2,66469 | 2,66469 |
| Contrainte $\sigma_{xx}$ moyenne | -0,72546 | -0,72546 |

- Rapport des déplacements maximaux : $0{,}240000$, pour $4{,}8/20=0{,}240000$ attendu.
- Écart maximal sur les contraintes de von Mises entre les deux cas : de l'ordre de $5\times10^{-14}$, donc identiques à la précision machine.
- Le déplacement maximal est horizontal et se situe au milieu des côtés chargés. Le haut et le bas, encastrés, restent fixes, d'où la forme en sablier.
- Aux nœuds, $\sigma_{xx}$ vaut -1,000 (à 0,1 % près) sur la partie centrale des côtés chargés ($2{,}5\le y\le 7{,}5$) : on retrouve la traction imposée de module 1, en compression. Elle s'en écarte près des coins (-0,23 au coin), où l'encastrement perturbe l'état de contrainte.

![Comparaison des deux matériaux](resultats/comparaison.png)

*Figure de comparaison (`comparaison.png`) : déformée ×5 colorée par la norme du déplacement (échelle commune), puis contrainte de von Mises par élément.*

### Sensibilité au maillage

Cas λ = μ = 4,8 :

| n | Nœuds | Éléments | Déplacement maximal | Von Mises maximal (par élément) |
|---|---|---|---|---|
| 20 | 441 | 800 | 0,378694 | 1,96611 |
| 40 | 1681 | 3200 | 0,379241 | 2,66469 |
| 80 | 6561 | 12800 | 0,379426 | 3,54672 |

Les déplacements convergent. Le maximum de von Mises, lui, augmente à chaque raffinement : il est porté par les quatre coins, là où l'encastrement rejoint un côté chargé (visible sur la figure). Il ne s'agit pas d'une valeur convergée et il ne doit pas être cité comme résultat sans cette réserve. Seuls les déplacements sont comparables d'un maillage à l'autre.

## Vérification

`verif_numpy.py` réassemble le même problème sans GetFEM (matrices $B_e$, $K_e$, charges consistantes, élimination de Dirichlet, résolution avec SciPy) sur le même maillage, puis compare :

```text
lambda_mu_4.8
  ecart max GetFEM / NumPy        : 1.76e-14   (max |u| = 0.379241)
  symetrie de K                   : 0.00e+00
  somme des charges (x, y)        : 0.00e+00, 0.00e+00
  somme des reactions Rx, Ry      : 5.28e-14, -7.16e-15   (equilibre : doit etre ~ 0)
  u_x moyen bord gauche           : +0.27647  (signe = vers la plaque)

lambda_mu_20
  ecart max GetFEM / NumPy        : 3.80e-15   (max |u| = 0.091018)
  ...
rapport max|u| (20 / 4.8) = 0.240000   attendu 0.240000
VERIFICATION REUSSIE
```

Cette vérification valide **l'implémentation** (assemblage, conditions aux limites, chargement), pas les choix de modélisation (voir [Limites](#limites)).

## ParaView

### Ouverture interactive

```bash
make paraview
```

Le script `ouvrir_paraview.py` construit la scène : les deux plaques côte à côte (la seconde décalée de 13), déformées par **Warp By Vector** sur le champ `Displacement` (amplification 5), colorées par `Displacement_magnitude` avec la même échelle fixe de 0 au maximum, légende, barre de couleur et caméra cadrée. Il peut aussi se lancer depuis un ParaView déjà ouvert (*View > Python Shell > Run Script*) : la scène précédente est remplacée, jamais dupliquée. Chaque étape cosmétique est protégée : si une commande n'existe pas dans votre version de ParaView, le script l'indique (« étape ignorée ») et continue.

Champs présents dans les fichiers VTU :

| Champ | Contenu |
|---|---|
| `Displacement` | vecteur déplacement (utilisé par Warp By Vector) |
| `Displacement_magnitude` | norme du déplacement, aux nœuds |
| `von_Mises` | contrainte équivalente de von Mises (plan), moyennée aux nœuds |
| `sigma_xx` | contrainte normale $\sigma_{xx}$, moyennée aux nœuds |

Pour une ouverture manuelle : `make paraview-brut`, puis *Filters > Warp By Vector* (Vectors = `Displacement`, Scale Factor = 5) et colorier par le champ voulu.

### Export sans interface

```bash
make paraview-export
```

ParaView (`pvbatch`) produit dans `resultats/paraview/` :

| Fichier | Contenu |
|---|---|
| `paraview_deplacement.png` | plaques colorées par la norme du déplacement |
| `paraview_von_mises.png` | plaques colorées par la contrainte de von Mises |
| `animation_paraview.gif` | mise en charge 0 → 1 → 0 : la géométrie et la couleur suivent la charge |
| `etat_paraview.pvsm` | état ParaView, à recharger par *File > Load State* (contient des chemins propres à la machine, non versionné) |

![Déplacement vu par ParaView](resultats/paraview/paraview_deplacement.png)

![Von Mises vu par ParaView](resultats/paraview/paraview_von_mises.png)

<p align="center">
  <img src="resultats/paraview/animation_paraview.gif" alt="Animation de la mise en charge exportée par ParaView" width="720">
</p>

*Animation exportée par ParaView (`animation_paraview.gif`) : charge de 0 à 1 puis retour, déformée amplifiée ×5, couleur = norme du déplacement avec échelle fixe.*

Variables d'environnement facultatives de `ouvrir_paraview.py` :

| Variable | Rôle | Défaut |
|---|---|---|
| `TP4_VTU1`, `TP4_VTU2` | chemins des deux fichiers VTU | dossier `resultats/` |
| `TP4_AMPLI` | amplification de la déformée | 5 |
| `TP4_ECART` | décalage de la seconde plaque | 13 |
| `TP4_EXPORT` | dossier d'export (active le mode export) | aucun |
| `TP4_PALETTE` | `manuel` force la palette viridis intégrée au script | palette de ParaView |

## Cibles du Makefile

| Cible | Action |
|---|---|
| `make help` | affiche l'aide et la version du Makefile |
| `make venv` | crée l'environnement virtuel |
| `make install` | installe numpy, scipy, matplotlib, pillow et getfem |
| `make check` | affiche les versions installées |
| `make run` | calcul GetFEM : nœuds, éléments, fichiers VTU |
| `make verif` | comparaison avec l'assemblage NumPy indépendant |
| `make figure` | figure de comparaison `comparaison.png` |
| `make gif` | animation `animation.gif` |
| `make paraview` | ouvre ParaView avec la scène complète |
| `make paraview-brut` | ouvre les deux VTU sans réglage |
| `make paraview-export` | export PNG, état et animation par ParaView sans interface |
| `make all` | `install`, `run`, `verif`, `figure`, `gif` |
| `make demo` | `all`, puis `paraview` |
| `make clean` | supprime le dossier `resultats/` |
| `make distclean` | supprime aussi l'environnement virtuel |

`make paraview-comparaison` est un alias de `make paraview`. Attention : `make clean` supprime tout `resultats/`, y compris les images versionnées utilisées par ce README (`git restore resultats` les récupère).

Variables, surchargeables en ligne de commande (exemple : `make run N=20 SENS=traction CP=0`) :

| Variable | Rôle | Défaut |
|---|---|---|
| `N` | carrés par côté du maillage | 40 |
| `SENS` | `compression` ou `traction` | `compression` |
| `CP` | 1 : $\lambda^{\ast}$ de contraintes planes ; 0 : $\lambda$ tel quel | 1 |
| `OUT` | dossier des résultats | `resultats` |
| `SYSTEM_SITE` | 1 : réutilise le GetFEM déjà installé | 0 |
| `PARAVIEW` | commande de ParaView | `paraview` |
| `PVBATCH` | commande `pvbatch` pour l'export | détectée automatiquement |
| `AMPLI` | amplification de la déformée dans ParaView | 5 |

## Options du script de calcul

```bash
python plaque_elasticite_getfem.py [--n N] [--sens {compression,traction}] [--sans-correction-cp] [--sortie DOSSIER]
```

| Option | Rôle | Défaut |
|---|---|---|
| `--n` | nombre de carrés par côté | 40 |
| `--sens` | sens de la charge sur les côtés gauche et droit | `compression` |
| `--sans-correction-cp` | n'applique pas le remplacement de $\lambda$ par $\lambda^{\ast}$ | désactivée |
| `--sortie` | dossier de sortie | `resultats` |

## Limites

- **Convention de contraintes planes.** Remplacer $\lambda$ par $\lambda^{\ast}$ est un choix de modélisation, pas un détail numérique : sans lui (`--sans-correction-cp`), le déplacement maximal du cas 1 passe de 0,379241 à 0,343229, soit environ 9,5 % d'écart. La convention attendue pour le TP doit être confirmée.
- **Singularités aux coins.** Les contraintes ne sont pas bornées en théorie aux quatre coins. Le maximum de von Mises dépend donc du maillage (voir [Sensibilité au maillage](#sensibilité-au-maillage)).
- **Champs P0.** Avec des éléments P1, les contraintes sont constantes par élément. Les valeurs nodales affichées par ParaView sont des moyennes : le maximum nodal de von Mises (2,2114) diffère du maximum par élément (2,66469) donné par le calcul. Les deux sont corrects mais ne sont pas la même grandeur.
- **Épaisseur.** Elle est prise égale à 1 : les charges sont des forces par unité d'épaisseur.
- **Maillage.** L'énoncé ne précise ni le type ni la taille du maillage : une triangulation régulière de 40 × 40 carrés est utilisée par défaut.
- **Portée de la vérification.** L'assemblage NumPy valide l'implémentation, pas la modélisation. Un test analytique complet (appuis glissants à la place de l'encastrement, qui donnent une compression uniaxiale de solution exacte) n'est pas implémenté.
- **Convergence.** Pour une solution régulière, l'erreur d'un élément P1 est en $O(h)$ en norme d'énergie. Elle est dégradée près des coins singuliers.
- **Animation GIF.** Limitée à 256 couleurs, elle présente un léger effet de bandes de couleur. Les fichiers PNG n'ont pas ce défaut.
- **Plates-formes.** Testé sous Linux (Ubuntu) : ParaView 5.11 pour l'interface et l'export, ParaView 6.2.1 pour l'interface. L'export (`make paraview-export`) n'a pas été essayé avec la version 6.2.1. La branche Windows du Makefile n'a pas été testée.

## Structure du dépôt

| Fichier ou dossier | Rôle |
|---|---|
| `plaque_elasticite_getfem.py` | calcul GetFEM, contraintes, export VTU et `donnees.npz` |
| `verif_numpy.py` | vérification par assemblage indépendant |
| `figure_comparaison.py` | figure de comparaison des deux matériaux |
| `animation_gif.py` | animation de la mise en charge (matplotlib) |
| `ouvrir_paraview.py` | scène ParaView (interactive ou export) |
| `assembler_gif.py` | assemble en GIF les images exportées par ParaView |
| `Makefile` | automatisation complète |
| `requirements.txt` | paquets Python : numpy, scipy, matplotlib, pillow (9.1 ou plus), getfem |
| `resultats/` | fichiers VTU, `donnees.npz`, figure et animation (versionnés, les images du README en dépendent) |
| `resultats/paraview/` | exemples d'export produits par ParaView |
| `.gitignore` | exclut l'environnement virtuel, les caches et les fichiers intermédiaires |
| `LICENSE` | licence MIT |

## Références

1. Y. Renard, K. Poulios. *GetFEM: Automated FE modeling of multiphysics problems based on a generic weak form language.* ACM Transactions on Mathematical Software, 47(1), 2020. <https://getfem.org>
2. J. Ahrens, B. Geveci, C. Law. *ParaView : An End-User Tool for Large Data Visualization.* Dans *The Visualization Handbook*, Elsevier, 2005.
3. P. G. Ciarlet. *The Finite Element Method for Elliptic Problems.* North-Holland, 1978 (réédition SIAM, 2002).
4. A. Ern, J.-L. Guermond. *Theory and Practice of Finite Elements.* Springer, Applied Mathematical Sciences 159, 2004.
5. P. G. Ciarlet. *Mathematical Elasticity, Volume I : Three-Dimensional Elasticity.* North-Holland, 1988.
6. S. P. Timoshenko, J. N. Goodier. *Theory of Elasticity.* McGraw-Hill, 3e édition, 1970.

## Contexte

Travail réalisé dans le cadre du module HPC-Mécanique, Master 2 CHPS (Calcul Haute Performance, Simulation), Université de Perpignan Via Domitia, année 2026-2027.

| Rôle | Nom |
|---|---|
| Auteur | [Yaya Touré](https://www.linkedin.com/in/yaya-toure-8251a4280/) |
| Enseignante du module | [Vo Anh Thuong Nguyen](https://www.linkedin.com/in/vo-anh-thuong-nguyen/) |

## Licence

Code, figures et animations de ce dépôt sont distribués sous licence MIT (voir [LICENSE](LICENSE)). GetFEM et ParaView sont installés séparément et restent soumis à leurs propres licences. L'énoncé du TP appartient à ses auteurs et n'est pas inclus dans ce dépôt.
