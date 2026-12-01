# -*- coding: utf-8 -*-
"""
Script ParaView du TP : ouvre les deux plaques cote a cote, deformees (Warp By Vector),
colorees par |u| avec la meme echelle de couleur, fleches de deplacement, camera cadree,
legende affichee.

Fleches : une grille reguliere de fleches rouges par plaque. La queue de chaque fleche est sur la
position initiale du point, la pointe sur sa position deformee (deplacement x amplification).

Bouton Play : le temps de ParaView est le facteur de charge (0 a 1). Un filtre programmable
multiplie les champs par ce facteur, donc Play anime la mise en charge (geometrie, couleurs et
fleches). A l'ouverture, le temps vaut 1 (pleine charge). Si ce filtre ne fonctionne pas dans votre
version de ParaView, la scene reste statique (message dans la console) et tout le reste marche.

Deux modes, meme scene dans les deux :

  1. Interactif (interface ParaView)
         make paraview
     ou, a la main, depuis le dossier src :
         paraview --script=ouvrir_paraview.py
     ou, dans ParaView deja ouvert : View > Python Shell > Run Script > ouvrir_paraview.py
     (relancable : la scene precedente est remplacee, jamais dupliquee).
     Si la fenetre d'accueil de ParaView (Getting Started) est ouverte, fermez-la : la scene
     s'affiche juste apres.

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
    TP4_FLECHES        : "0" pour ne pas afficher les fleches de deplacement (defaut 1)
    TP4_ANIMATION      : "0" pour desactiver l'animation par le bouton Play (defaut 1)

Chaque etape cosmetique est protegee : si une commande n'existe pas dans votre version de
ParaView, le script le signale ("etape ignoree") et continue au lieu de s'arreter.
"""
import builtins
import os

from paraview.simple import *  # noqa: F401,F403
from paraview import servermanager

# Un filtre programmable (voir plus bas) injecte les fonctions de numpy_interface dans l'espace de noms
# de ce script : min, max, abs, sum, all, any et divmod sont alors remplacees par des versions qui
# n'acceptent plus des nombres simples. On garde donc les fonctions d'origine.
_min, _max, _abs = builtins.min, builtins.max, builtins.abs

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
N_PAS = 41  # pas de temps annonces a ParaView (facteur de charge de 0 a 1)
N_FLECHES_X = 6  # fleches par ligne (de bord a bord de la plaque)
N_FLECHES_Y = 5  # lignes de fleches (a mi-hauteur de cinq bandes : pas de fleche sur les bords encastres)
COULEUR_FLECHES = [0.85, 0.10, 0.10]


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
    """Dossiers ou chercher les fichiers : 'resultats' a la racine du depot, a cote du script, dossier courant."""
    bases = []
    try:
        bases.append(os.path.dirname(os.path.abspath(__file__)))
    except NameError:  # script lance depuis la console Python de ParaView
        pass
    bases.append(os.getcwd())
    bases.append(os.path.expanduser("~"))
    for base in bases:
        yield os.path.join(base, os.pardir, "resultats")  # script dans src/, resultats/ a la racine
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
fleches_actives = os.environ.get("TP4_FLECHES", "1") != "0"
animation_demandee = os.environ.get("TP4_ANIMATION", "1") != "0"


# ------------------------------------------------------------------ nettoyage (script relancable)
def nettoyer():
    """Supprime ce qu'une execution precedente a cree, puis les lecteurs charges a la main."""
    # ordre : d'abord ce qui est en aval, puis ce dont cela depend
    noms = ["legende"]
    for etiquette in (ETIQ1, ETIQ2):
        noms += ["fleches " + etiquette, "glyphes " + etiquette, "echantillon " + etiquette]
    noms += ["grille fleches"]
    for etiquette in (ETIQ1, ETIQ2):
        noms += ["plaque " + etiquette, "deformee " + etiquette, "chargement " + etiquette]
    for nom in noms:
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
# Filtre programmable : multiplie tous les champs reels par le facteur de charge, lu dans le temps
# demande par ParaView (0 a 1). Probleme lineaire : u(t) = t * u. Sans temps demande : pleine charge.
SCRIPT_CHARGEMENT = """
executive = self.GetExecutive()
infos = executive.GetOutputInformation(0)
tau = 1.0
if infos.Has(executive.UPDATE_TIME_STEP()):
    tau = infos.Get(executive.UPDATE_TIME_STEP())
facteur = float(tau)
if facteur < 0.0:  # (min et max sont remplaces par ceux de numpy_interface dans ce contexte)
    facteur = 0.0
if facteur > 1.0:
    facteur = 1.0
entree = inputs[0]
output.ShallowCopy(entree.VTKObject)
for nom in entree.PointData.keys():
    tableau = entree.PointData[nom]
    if tableau.dtype.kind == "f":
        output.PointData.append(facteur * tableau, nom)
for nom in entree.CellData.keys():
    tableau = entree.CellData[nom]
    if tableau.dtype.kind == "f":
        output.CellData.append(facteur * tableau, nom)
"""

# Annonce a ParaView les pas de temps (sans cela, le bouton Play n'a rien a parcourir).
SCRIPT_TEMPS = """
executive = self.GetExecutive()
infos = executive.GetOutputInformation(0)
pas = @PAS@
infos.Remove(executive.TIME_STEPS())
infos.Remove(executive.TIME_RANGE())
for t in pas:
    infos.Append(executive.TIME_STEPS(), t)
infos.Append(executive.TIME_RANGE(), pas[0])
infos.Append(executive.TIME_RANGE(), pas[-1])
"""
PAS = [i / float(N_PAS - 1) for i in range(N_PAS)]


def creer_chargement(lecteur, nom):
    """Filtre qui applique le facteur de charge (= temps de l'animation) a tous les champs."""
    filtre = ProgrammableFilter(Input=lecteur)
    filtre.Script = SCRIPT_CHARGEMENT
    filtre.RequestInformationScript = SCRIPT_TEMPS.replace("@PAS@", repr(PAS))
    RenameSource("chargement " + nom, filtre)
    return filtre


def chargement_valide(filtre, lecteur):
    """A pleine charge, le filtre doit rendre la plaque complete avec la meme norme maximale."""
    filtre.UpdatePipeline(1.0)
    n_filtre = filtre.GetDataInformation().GetNumberOfPoints()
    n_lecteur = lecteur.GetDataInformation().GetNumberOfPoints()
    max_filtre = filtre.PointData["Displacement_magnitude"].GetRange()[1]
    max_lecteur = lecteur.PointData["Displacement_magnitude"].GetRange()[1]
    return n_filtre == n_lecteur > 0 and _abs(max_filtre - max_lecteur) <= 1e-9 * _max(1.0, _abs(max_lecteur))


def charger(fichier, nom, decalage):
    """Lit le VTU, ajoute le filtre de charge (animation), Warp By Vector, decale la plaque si besoin."""
    lecteur = XMLUnstructuredGridReader(FileName=[fichier])
    RenameSource(nom, lecteur)
    lecteur.UpdatePipeline()
    amont = lecteur
    if animation_demandee:
        filtre = essayer("filtre de chargement", lambda: creer_chargement(lecteur, nom))
        if filtre is not None:
            if essayer("controle du filtre de chargement", lambda: chargement_valide(filtre, lecteur)):
                amont = filtre
            else:
                avertir("animation Play indisponible pour %s : scene statique" % nom)
                essayer("suppression du filtre", lambda: Delete(filtre))
    warp = WarpByVector(Input=amont)
    warp.Vectors = ["POINTS", "Displacement"]
    warp.ScaleFactor = ampli
    RenameSource("deformee " + nom, warp)
    sortie = warp
    if decalage:
        sortie = Transform(Input=warp)
        sortie.Transform = "Transform"
        sortie.Transform.Translate = [decalage, 0.0, 0.0]
        RenameSource("plaque " + nom, sortie)
    return lecteur, amont, warp, sortie


lecteur1, amont1, warp1, plaque1 = charger(fichier1, ETIQ1, 0.0)
lecteur2, amont2, warp2, plaque2 = charger(fichier2, ETIQ2, ecart)
lecteurs = (lecteur1, lecteur2)
warps = (warp1, warp2)
plaques = (plaque1, plaque2)
amonts = (amont1, amont2)
animation_temporelle = amont1 is not lecteur1 and amont2 is not lecteur2


# ------------------------------------------------------------------ temps (bouton Play)
def fixer_temps(t):
    """Place l'animation (et la vue) au facteur de charge t."""
    GetAnimationScene().AnimationTime = t
    essayer("temps de la vue", lambda: setattr(vue, "ViewTime", t))


def configurer_animation():
    scene = GetAnimationScene()
    scene.UpdateAnimationUsingDataTimeSteps()
    # "Real Time" est deprecie (et ouvre une fenetre d'avertissement bloquante) : on suit les pas de temps
    essayer("mode Play", lambda: setattr(scene, "PlayMode", "Snap To TimeSteps"))
    fixer_temps(1.0)  # a l'ouverture : pleine charge


if animation_temporelle:
    essayer("configuration de l'animation", configurer_animation)


# ------------------------------------------------------------------ fleches de deplacement
fleches = []  # sorties affichees (Glyph, ou Transform pour la 2e plaque)
glyphes = []  # filtres Glyph (leur echelle sert au mode de repli de l'export)


def creer_grille(lecteur):
    """Grille reguliere de points de depart des fleches, dans le repere initial de la plaque."""
    xmin, xmax, ymin, ymax = lecteur.GetDataInformation().GetBounds()[:4]
    eps = 1e-6 * (xmax - xmin)  # points de bord legerement a l'interieur : toujours trouves dans le maillage
    hy = (ymax - ymin) / (2.0 * N_FLECHES_Y)
    grille = Plane()
    grille.Origin = [xmin + eps, ymin + hy, 0.0]
    grille.Point1 = [xmax - eps, ymin + hy, 0.0]
    grille.Point2 = [xmin + eps, ymax - hy, 0.0]
    grille.XResolution = N_FLECHES_X - 1
    grille.YResolution = N_FLECHES_Y - 1
    RenameSource("grille fleches", grille)
    return grille


def creer_fleches(amont, nom, decalage, grille):
    """Fleches : queue sur la position initiale, pointe sur la position deformee (u x amplification)."""
    try:
        echantillon = ResampleWithDataset(SourceDataArrays=amont, DestinationMesh=grille)
    except Exception:  # noqa: BLE001  (anciens noms des proprietes)
        echantillon = ResampleWithDataset(Input=amont, Source=grille)
    RenameSource("echantillon " + nom, echantillon)
    glyphe = Glyph(Input=echantillon, GlyphType="Arrow")
    glyphe.OrientationArray = ["POINTS", "Displacement"]
    glyphe.ScaleArray = ["POINTS", "Displacement"]
    glyphe.VectorScaleMode = "Scale by Magnitude"
    glyphe.ScaleFactor = ampli
    glyphe.GlyphMode = "All Points"

    def forme():
        glyphe.GlyphType.TipRadius = 0.13
        glyphe.GlyphType.TipLength = 0.30
        glyphe.GlyphType.ShaftRadius = 0.05

    essayer("forme des fleches", forme)
    RenameSource("glyphes " + nom, glyphe)
    sortie = glyphe
    if decalage:
        sortie = Transform(Input=glyphe)
        sortie.Transform = "Transform"
        sortie.Transform.Translate = [decalage, 0.0, 0.0]
    RenameSource("fleches " + nom, sortie)
    return sortie, glyphe


def creer_toutes_les_fleches():
    grille = creer_grille(lecteur1)
    for amont, nom, decalage in ((amont1, ETIQ1, 0.0), (amont2, ETIQ2, ecart)):
        sortie, glyphe = creer_fleches(amont, nom, decalage, grille)
        fleches.append(sortie)
        glyphes.append(glyphe)


def afficher_fleches(visible=True):
    legende = FindSource("legende")
    if legende is not None and fleches:  # la legende ne mentionne les fleches que si elles sont visibles
        essayer("legende", lambda: setattr(legende, "Text", texte_legende(visible)))
    for sortie in fleches:
        if not visible:
            Hide(sortie, vue)
            continue
        affichage = Show(sortie, vue)

        def style(a=affichage):
            try:
                ColorBy(a, None)  # couleur unie (deja le cas par defaut dans certaines versions)
            except Exception:  # noqa: BLE001
                pass
            a.AmbientColor = COULEUR_FLECHES
            a.DiffuseColor = COULEUR_FLECHES
            a.Specular = 0.0

        essayer("couleur des fleches", style)


if fleches_actives:
    essayer("fleches de deplacement", creer_toutes_les_fleches)

for plaque in plaques:
    affichage = Show(plaque, vue)
    essayer("representation Surface", lambda a=affichage: a.SetRepresentationType("Surface"))
afficher_fleches(True)


# ------------------------------------------------------------------ couleurs
def plage(champ):
    """Intervalle commun aux deux plaques pour un champ nodal (meme echelle de couleur)."""
    mini = _min(l.PointData[champ].GetRange()[0] for l in lecteurs)
    maxi = _max(l.PointData[champ].GetRange()[1] for l in lecteurs)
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


def texte_legende(avec_fleches):
    lignes = ["Gauche : lambda = mu = 4.8 (E = 12)     Droite : lambda = mu = 20 (E = 50)"]
    if avec_fleches:
        lignes.append("Deformee et fleches (deplacement) amplifiees x%g" % ampli)
    else:
        lignes.append("Deformee amplifiee x%g" % ampli)
    if animation_temporelle and not export:
        lignes.append("Bouton Play : mise en charge (temps = facteur de charge, de 0 a 1)")
    return "\n".join(lignes)


def ajouter_legende():
    texte = Text()
    texte.Text = texte_legende(bool(fleches))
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
        facteur = _min(ZOOM, 0.65 * largeur / float(_max(hauteur, 1)))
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
            for source in [plaque2] + list(fleches):
                if hasattr(source, "Transform"):
                    commande(proxy=source.Transform)
            return


# ni erreur ni fenetre de message si la commande n'existe pas : la 1re plaque est de toute facon
# selectionnee juste apres, donc aucun cadre n'est affiche
try:
    masquer_cadre_transform()
except Exception:  # noqa: BLE001
    pass
essayer("source active", lambda: SetActiveSource(plaque1))


# ------------------------------------------------------------------ export sans interface
def regler_charge(t, calculateurs=()):
    """Place la scene au facteur de charge t. Normal : le temps de ParaView ; repli : echelles et couleurs."""
    if animation_temporelle:
        fixer_temps(t)
        return
    for warp in warps:
        warp.ScaleFactor = ampli * t
    for glyphe in glyphes:
        glyphe.ScaleFactor = ampli * t
    for calc in calculateurs:
        calc.Function = "Displacement_magnitude*%.6f" % t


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
    afficher_fleches(False)  # le champ colore est une contrainte : pas de fleches de deplacement
    colorer("von_Mises", 0.0, vmax_vm, "von Mises")
    Render(vue)
    chemin = os.path.join(dossier, "paraview_von_mises.png")
    SaveScreenshot(chemin, vue, ImageResolution=taille)
    avertir("ecrit : " + chemin)

    afficher_fleches(True)
    colorer("Displacement_magnitude", 0.0, vmax_u, "Norme du deplacement")
    Render(vue)
    chemin = os.path.join(dossier, "etat_paraview.pvsm")
    SaveState(chemin)
    avertir("ecrit : " + chemin)

    # animation : mise en charge 0 -> 1 puis retour (probleme lineaire : u(t) = t * u).
    # La geometrie (amplification), la couleur (|u| * t) ET les fleches suivent la charge : au repos tout
    # est violet. Normalement le filtre de chargement s'en charge (temps = facteur de charge) ; sinon,
    # mode de repli avec un Calculator pour la couleur.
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

    if not animation_temporelle:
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
        regler_charge(t, calculateurs)
        Render(vue)
        SaveScreenshot(os.path.join(images, "image_%03d.png" % k), vue, ImageResolution=petite)
    regler_charge(1.0, calculateurs)
    if calculateurs:
        for warp, amont in zip(warps, amonts):
            warp.Input = amont
        for calc in calculateurs:
            Delete(calc)
        colorer("Displacement_magnitude", 0.0, vmax_u, "Norme du deplacement")
    avertir("ecrit : %d images dans %s" % (len(profil), images))


cadrer()
Render(vue)
if export:
    exporter(export)

print("ParaView : plaques ouvertes (gauche lambda=mu=4.8, droite lambda=mu=20, amplification x%g, "
      "|u| max = %.4f)" % (ampli, vmax_u))
print("  fleches de deplacement : %s ; bouton Play : %s" % (
    "oui" if fleches else "non",
    "oui (temps = facteur de charge, de 0 a 1)" if animation_temporelle else "non (scene statique)"))
