# -*- coding: utf-8 -*-
"""
Assemble en GIF les images d'animation exportees par ParaView (ouvrir_paraview.py, mode export).

Usage :
    python assembler_gif.py <dossier_images> <sortie.gif> [--garder]

Les images (image_000.png, image_001.png, ...) forment un aller-retour : mise en charge puis retour
au repos. Pause de 0,6 s au repos et de 1 s a pleine charge. Le GIF commence sur la pleine charge
(premiere image visible = plaques deformees) et boucle sans saut. Les images sont supprimees apres
assemblage, sauf avec --garder.
"""
import glob
import os
import sys

from PIL import Image

DUREE = 70
PAUSE_REPOS = 600
PAUSE_CHARGE = 1000


def main(dossier, sortie, garder):
    chemins = sorted(glob.glob(os.path.join(dossier, "image_*.png")))
    if len(chemins) < 2:
        sys.exit("Aucune image image_*.png dans %s (lancez d'abord : make paraview-export)" % dossier)
    images = [Image.open(c).convert("RGB") for c in chemins]

    # l'aller-retour a 2*n_montee - 2 images : la pleine charge est l'image n_montee - 1
    n_montee = (len(images) + 2) // 2
    pleine = n_montee - 1

    # une seule palette de 256 couleurs pour toutes les images (pas de scintillement), calculee sur une
    # mosaique de 5 images etalees sur la mise en charge pour representer tout le degrade de couleurs.
    # FASTOCTREE donne ici l'erreur la plus faible et le fichier le plus leger ; pas de tramage.
    echantillon = sorted({0, pleine // 4, pleine // 2, (3 * pleine) // 4, pleine})
    largeur, hauteur = images[0].size
    mosaique = Image.new("RGB", (largeur, hauteur * len(echantillon)))
    for j, i in enumerate(echantillon):
        mosaique.paste(images[i], (0, j * hauteur))
    palette = mosaique.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    cadres = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in images]

    durees = [DUREE] * len(cadres)
    durees[0] = PAUSE_REPOS
    durees[pleine] = PAUSE_CHARGE

    # l'animation commence sur la pleine charge : on fait tourner la liste d'images (la boucle reste continue)
    cadres = cadres[pleine:] + cadres[:pleine]
    durees = durees[pleine:] + durees[:pleine]

    cadres[0].save(sortie, save_all=True, append_images=cadres[1:], duration=durees, loop=0, disposal=1)
    print("animation ParaView : %s  (%d images, %.2f Mo)" % (sortie, len(cadres), os.path.getsize(sortie) / 1e6))

    if not garder:
        for chemin in chemins:
            os.remove(chemin)
        try:
            os.rmdir(dossier)
        except OSError:
            pass


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    main(args[0], args[1], "--garder" in sys.argv)
