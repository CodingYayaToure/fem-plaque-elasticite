# -*- coding: utf-8 -*-
"""
Script ParaView du TP : ouvre les deux plaques cote a cote, deformees (Warp By Vector),
colorees par |u| avec la meme echelle de couleur, camera cadree, legende affichee.

Deux modes, meme scene dans les deux :

  1. Interactif (interface ParaView)
         make paraview
     ou, a la main, depuis le dossier du TP :
         paraview --script=ouvrir_paraview.py
     ou, dans ParaView deja ouvert : View > Python Shell > Run Script > ouvrir_paraview.py
     (relancable : la scene precedente est remplacee, jamais dupliquee).

  2. Export sans interface (pvbatch)
         make paraview-export
     Ecrit, dans <resultats>/paraview/ : paraview_deplacement.png, paraview_von_mises.png,
     etat_paraview.pvsm (a recharger via File > Load State) et les images de l'animation
     (assemblees en GIF par assembler_gif.py).

Variables d'environnement facultatives :
    TP4_VTU1, TP4_VTU2 : chemins des fichiers VTU
    TP4_AMPLI          : amplification de la deformee (defaut 5)
    TP4_ECART          : decalage de la 2e plaque (defaut 13)
    TP4_EXPORT         : dossier de sortie ; si renseigne, mode export (voir 2.)
    TP4_PALETTE        : "manuel" pour forcer la palette viridis integree au script

Chaque etape cosmetique est protegee : si une commande n'existe pas dans votre version de
ParaView, le script le signale ("etape ignoree") et continue au lieu de s'arreter.
"""
import os

from paraview.simple import *  # noqa: F401,F403
from paraview import servermanager

NOM1 = "plaque_lambda_mu_4.8.vtu"
NOM2 = "plaque_lambda_mu_20.vtu"
ETIQ1 = "lambda=mu=4.8"
ETIQ2 = "lambda=mu=20"

# viridis (matplotlib) echantillonnee en 9 points : repli si la palette n'existe pas dans ParaView
VIRIDIS = [
    (0.2670, 0.0049, 0.3294),
    (0.2788, 0.1755, 0.4834),
    (0.2297, 0.3224, 0.5457),
    (0.1727, 0.4488, 0.5579),
    (0.1276, 0.5669, 0.5506),
    (0.1579, 0.6838, 0.5017),
    (0.3692, 0.7889, 0.3829),
    (0.6785, 0.8637, 0.1895),
    (0.9932, 0.9062, 0.1439),
]

ZOOM = 1.5  # zoom applique apres le cadrage automatique
N_MONTEE = 22  # images de la mise en charge 0 -> 1 ; l'animation fait l'aller-retour (42 images)


def avertir(texte):
    print("[ouvrir_paraview] " + texte)


def essayer(libelle, action):
    """Execute action ; en cas d'erreur, la signale et continue (differences entre versions)."""
    try:
        return action()
    except Exception as erreur:  # noqa: BLE001
        avertir("etape ignoree (%s) : %s" % (libelle, erreur))
        return None


# ------------------------------------------------------------------ fichiers
def dossiers_candidats():
    """Dossiers ou chercher les fichiers : a cote du script, dossier courant, puis leurs 'resultats'."""
    bases = []
    try:
        bases.append(os.path.dirname(os.path.abspath(__file__)))
    except NameError:  # script lance depuis la console Python de ParaView
        pass
    bases.append(os.getcwd())
    bases.append(os.path.expanduser("~"))
    for base in bases:
        yield os.path.join(base, "resultats")
        yield base


def trouver(nom, variable):
    """Chemin de nom : variable d'environnement d'abord, sinon recherche dans les dossiers candidats."""
    force = os.environ.get(variable)
    if force:
        return force
    for dossier in dossiers_candidats():
        chemin = os.path.join(dossier, nom)
        if os.path.isfile(chemin):
            return chemin
    raise IOError("Fichier introuvable : %s. Lancez 'make run' puis relancez, ou definissez %s." % (nom, variable))


fichier1 = trouver(NOM1, "TP4_VTU1")
fichier2 = trouver(NOM2, "TP4_VTU2")
ampli = float(os.environ.get("TP4_AMPLI", "5"))
ecart = float(os.environ.get("TP4_ECART", "13"))
export = os.environ.get("TP4_EXPORT")


# ------------------------------------------------------------------ nettoyage (script relancable)
def nettoyer():
    """Supprime ce qu'une execution precedente a cree, puis les lecteurs charges a la main."""
    for nom in ("legende", "plaque " + ETIQ1, "plaque " + ETIQ2, "deformee " + ETIQ1, "deformee " + ETIQ2):
        source = FindSource(nom)
        if source is not None:
            essayer("suppression de " + nom, lambda s=source: Delete(s))
    noms_fichiers = {NOM1, NOM2, os.path.basename(fichier1), os.path.basename(fichier2)}
    for proxy in list(GetSources().values()):
        try:
            fichiers = [os.path.basename(f) for f in proxy.FileName]
        except Exception:  # noqa: BLE001  (source sans FileName)
            continue
        if noms_fichiers.intersection(fichiers):
            essayer("suppression d'un lecteur", lambda p=proxy: Delete(p))


nettoyer()
vue = GetActiveViewOrCreate("RenderView")
if export:
    essayer("fond blanc", lambda: LoadPalette("WhiteBackground"))


# ------------------------------------------------------------------ pipeline
def charger(fichier, nom, decalage):
    """Lit le VTU, applique Warp By Vector sur Displacement, decale la plaque si besoin."""
    lecteur = XMLUnstructuredGridReader(FileName=[fichier])
    RenameSource(nom, lecteur)
    lecteur.UpdatePipeline()
    warp = WarpByVector(Input=lecteur)
    warp.Vectors = ["POINTS", "Displacement"]
    warp.ScaleFactor = ampli
    RenameSource("deformee " + nom, warp)
    sortie = warp
    if decalage:
        sortie = Transform(Input=warp)
        sortie.Transform = "Transform"
        sortie.Transform.Translate = [decalage, 0.0, 0.0]
        RenameSource("plaque " + nom, sortie)
    return lecteur, warp, sortie


lecteur1, warp1, plaque1 = charger(fichier1, ETIQ1, 0.0)
lecteur2, warp2, plaque2 = charger(fichier2, ETIQ2, ecart)
lecteurs = (lecteur1, lecteur2)
warps = (warp1, warp2)
plaques = (plaque1, plaque2)

for plaque in plaques:
    affichage = Show(plaque, vue)
    essayer("representation Surface", lambda a=affichage: a.SetRepresentationType("Surface"))


# ------------------------------------------------------------------ couleurs
def plage(champ):
    """Intervalle commun aux deux plaques pour un champ nodal (meme echelle de couleur)."""
    mini = min(l.PointData[champ].GetRange()[0] for l in lecteurs)
    maxi = max(l.PointData[champ].GetRange()[1] for l in lecteurs)
    return mini, maxi


def viridis_manuel(table, vmin, vmax):
    points = []
    for i, (r, g, b) in enumerate(VIRIDIS):
        points += [vmin + (vmax - vmin) * i / (len(VIRIDIS) - 1), r, g, b]
    table.RGBPoints = points
    essayer("espace colorimetrique", lambda: setattr(table, "ColorSpace", "RGB"))


def appliquer_palette(table, vmin, vmax):
    """Viridis de ParaView si elle existe (le nom varie selon les versions), sinon points internes."""
    if os.environ.get("TP4_PALETTE", "").lower() != "manuel":
        noms = []
        try:
            presets = servermanager.vtkSMTransferFunctionPresets.GetInstance()
            noms = [presets.GetPresetName(i) for i in range(presets.GetNumberOfPresets())]
        except Exception:  # noqa: BLE001
            noms = ["Viridis (matplotlib)"]
        candidats = [n for n in noms if "viridis" in n.lower()]
        for nom in candidats:
            try:
                table.ApplyPreset(nom, True)
                table.RescaleTransferFunction(vmin, vmax)
                return nom
            except Exception:  # noqa: BLE001
                continue
    viridis_manuel(table, vmin, vmax)
    table.RescaleTransferFunction(vmin, vmax)
    return "viridis (points de controle internes)"


def colorer(champ, vmin, vmax, titre):
    """Colore les deux plaques par un champ nodal, meme echelle fixe, barre de couleur a droite."""
    for plaque in plaques:
        affichage = GetDisplayProperties(plaque, view=vue)
        deja_colore = bool(affichage.ColorArrayName and affichage.ColorArrayName[1])
        if deja_colore:  # pas de barre a masquer au tout premier appel
            essayer("masquer l'ancienne barre", lambda a=affichage: a.SetScalarBarVisibility(vue, False))
        ColorBy(affichage, ("POINTS", champ))
    table = GetColorTransferFunction(champ)
    appliquer_palette(table, vmin, vmax)
    essayer("echelle fixe", lambda: setattr(table, "AutomaticRescaleRangeMode", "Never"))
    table.RescaleTransferFunction(vmin, vmax)
    GetDisplayProperties(plaque1, view=vue).SetScalarBarVisibility(vue, True)

    def titre_barre():
        barre = GetScalarBar(table, vue)
        barre.Title = titre
        barre.ComponentTitle = ""

    essayer("titre de la barre", titre_barre)


def ajouter_legende():
    texte = Text()
    texte.Text = ("Gauche : lambda = mu = 4.8 (E = 12)     Droite : lambda = mu = 20 (E = 50)\n"
                  "Deformee amplifiee x%g" % ampli)
    RenameSource("legende", texte)
    affichage = Show(texte, vue)
    for place in ("Upper Center", "UpperCenter", "Upper Left Corner", "UpperLeftCorner"):
        try:
            affichage.WindowLocation = place
            break
        except Exception:  # noqa: BLE001
            continue
    essayer("taille de la legende", lambda: setattr(affichage, "FontSize", 16))


def cadrer():
    """Cadre les deux plaques (ResetCamera cadre une sphere englobante : zoom de rattrapage)."""
    essayer("mode 2D", lambda: setattr(vue, "InteractionMode", "2D"))
    try:
        ResetCamera(vue)
    except Exception:  # noqa: BLE001
        essayer("cadrage camera", lambda: vue.ResetCamera())

    def zoom():
        # les deux plaques font ~23 x 10 : sur une vue peu large le zoom est reduit pour garder la place
        # de la barre de couleur a droite
        largeur, hauteur = vue.ViewSize
        facteur = min(ZOOM, 0.65 * largeur / float(max(hauteur, 1)))
        camera = GetActiveCamera()
        camera.Dolly(facteur)
        if camera.GetParallelProjection():
            camera.SetParallelScale(camera.GetParallelScale() / facteur)

    essayer("zoom", zoom)


vmax_u = plage("Displacement_magnitude")[1]
colorer("Displacement_magnitude", 0.0, vmax_u, "Norme du deplacement")
essayer("legende", ajouter_legende)
essayer("orientation", lambda: setattr(vue, "OrientationAxesVisibility", 1))


def masquer_cadre_transform():
    """Masque le cadre de manipulation du filtre Transform (nom de la commande selon la version)."""
    for nom in ("HideInteractiveWidgets", "Hide3DWidgets"):
        commande = globals().get(nom)
        if commande is not None:
            commande(proxy=plaque2.Transform)
            return


# ni erreur ni fenetre de message si la commande n'existe pas : la 1re plaque est de toute facon
# selectionnee juste apres, donc aucun cadre n'est affiche
try:
    masquer_cadre_transform()
except Exception:  # noqa: BLE001
    pass
essayer("source active", lambda: SetActiveSource(plaque1))


# ------------------------------------------------------------------ export sans interface
def exporter(dossier):
    os.makedirs(dossier, exist_ok=True)
    taille = [1600, 800]
    essayer("taille de vue", lambda: setattr(vue, "ViewSize", taille))
    cadrer()
    Render(vue)

    chemin = os.path.join(dossier, "paraview_deplacement.png")
    SaveScreenshot(chemin, vue, ImageResolution=taille)
    avertir("ecrit : " + chemin)

    vmin_vm, vmax_vm = plage("von_Mises")
    colorer("von_Mises", 0.0, vmax_vm, "von Mises")
    Render(vue)
    chemin = os.path.join(dossier, "paraview_von_mises.png")
    SaveScreenshot(chemin, vue, ImageResolution=taille)
    avertir("ecrit : " + chemin)

    colorer("Displacement_magnitude", 0.0, vmax_u, "Norme du deplacement")
    Render(vue)
    chemin = os.path.join(dossier, "etat_paraview.pvsm")
    SaveState(chemin)
    avertir("ecrit : " + chemin)

    # animation : mise en charge 0 -> 1 puis retour (probleme lineaire : u(t) = t * u).
    # La geometrie (amplification) ET la couleur (|u| * t) suivent la charge : au repos tout est violet.
    images = os.path.join(dossier, "images_animation")
    os.makedirs(images, exist_ok=True)
    montee = [i / float(N_MONTEE - 1) for i in range(N_MONTEE)]
    profil = montee + montee[-2:0:-1]
    petite = [1000, 500]
    essayer("taille de vue", lambda: setattr(vue, "ViewSize", petite))

    calculateurs = []

    def inserer_calculateurs():
        for lecteur, warp in zip(lecteurs, warps):
            calc = Calculator(Input=lecteur)
            calc.ResultArrayName = "u_anim"
            calc.Function = "Displacement_magnitude"
            calc.UpdatePipeline()
            warp.Input = calc
            calculateurs.append(calc)
        return True

    couleur_suit_la_charge = essayer("couleur variable pendant l'animation", inserer_calculateurs)
    if couleur_suit_la_charge:
        for plaque in plaques:  # le nouveau tableau doit exister avant ColorBy (sinon : "array range")
            plaque.UpdatePipeline()
        Render(vue)
        colorer("u_anim", 0.0, vmax_u, "Norme du deplacement")
    else:
        avertir("animation avec couleurs figees (champ a pleine charge)")
    for warp in warps:
        warp.ScaleFactor = ampli
    cadrer()
    for k, t in enumerate(profil):
        for warp in warps:
            warp.ScaleFactor = ampli * t
        for calc in calculateurs:
            calc.Function = "Displacement_magnitude*%.6f" % t
        Render(vue)
        SaveScreenshot(os.path.join(images, "image_%03d.png" % k), vue, ImageResolution=petite)
    for warp, lecteur in zip(warps, lecteurs):
        warp.ScaleFactor = ampli
        warp.Input = lecteur
    for calc in calculateurs:
        Delete(calc)
    avertir("ecrit : %d images dans %s" % (len(profil), images))


cadrer()
Render(vue)
if export:
    exporter(export)

print("ParaView : plaques ouvertes (gauche lambda=mu=4.8, droite lambda=mu=20, amplification x%g, "
      "|u| max = %.4f)" % (ampli, vmax_u))
