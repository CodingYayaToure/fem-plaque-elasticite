# -*- coding: utf-8 -*-
"""
Convertit un enregistrement d'ecran (webm, mp4, mkv...) en GIF anime leger, avec ffmpeg.

Usage :
    python video_vers_gif.py <video> <sortie.gif> [--debut S] [--duree S] [--largeur PX] [--fps N]
                             [--recadrage L:H:X:Y]

  --debut      instant (secondes) a partir duquel on garde la video (defaut 0)
  --duree      duree conservee en secondes (defaut : jusqu'a la fin)
  --largeur    largeur du GIF en pixels (defaut 1000)
  --fps        images par seconde (defaut 10)
  --recadrage  zone a garder, largeur:hauteur:x:y en pixels de la video (defaut : tout l'ecran)

Exemple, pour l'interface de ParaView sous Ubuntu (enregistreur de GNOME : Ctrl+Maj+Alt+R) :
    python video_vers_gif.py ~/Videos/Screencasts/enregistrement.webm animation_interface.gif --duree 8
"""
import argparse
import os
import shutil
import subprocess
import sys


def construire_filtre(fps, largeur, recadrage):
    filtres = ["fps=%d" % fps]
    if recadrage:
        filtres.append("crop=%s" % recadrage)
    filtres.append("scale=%d:-1:flags=lanczos" % largeur)
    palette = "split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
    return ",".join(filtres) + "," + palette


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("sortie")
    ap.add_argument("--debut", type=float, default=0.0)
    ap.add_argument("--duree", type=float, default=None)
    ap.add_argument("--largeur", type=int, default=1000)
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--recadrage", default=None, help="largeur:hauteur:x:y")
    args = ap.parse_args()

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        sys.exit("ffmpeg introuvable. Installez-le (Debian/Ubuntu : sudo apt install ffmpeg) puis relancez.")
    if not os.path.isfile(args.video):
        sys.exit("Enregistrement introuvable : %s" % args.video)
    dossier = os.path.dirname(os.path.abspath(args.sortie))
    os.makedirs(dossier, exist_ok=True)

    commande = [ffmpeg, "-y", "-loglevel", "error", "-ss", str(args.debut)]
    if args.duree is not None:
        commande += ["-t", str(args.duree)]
    commande += ["-i", args.video, "-vf", construire_filtre(args.fps, args.largeur, args.recadrage), "-loop", "0", args.sortie]
    resultat = subprocess.run(commande)
    if resultat.returncode != 0:
        sys.exit("ffmpeg a echoue (code %d)." % resultat.returncode)
    print("GIF de l'interface : %s  (%.2f Mo)" % (args.sortie, os.path.getsize(args.sortie) / 1e6))


if __name__ == "__main__":
    main()
