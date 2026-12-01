# =============================================================================
#  TP FEM IV : plaque en elasticite plane (GetFEM) -> ParaView
#
#  Enchainement complet : environnement virtuel -> paquets -> simulation GetFEM
#                         -> verification -> figure -> animation GIF -> ParaView
#
#  Ce Makefile et les scripts sont dans src/ ; les resultats sont ecrits dans ../resultats.
#  Depuis la racine du depot : make -C src <cible>   (ou : cd src, puis make <cible>)
#
#  Demarrage rapide :
#      make all             # tout, sauf l'ouverture de ParaView
#      make paraview        # ouvre ParaView : plaques deformees, colorees par |u|, cote a cote
#      make paraview-export # sans interface : PNG, etat .pvsm et GIF produits par ParaView
#      make gif-interface VIDEO=enregistrement.webm   # GIF de l'interface ParaView a partir d'un enregistrement d'ecran
#      make demo            # all + paraview
#
#  GetFEM deja installe sur la machine ? Reutilisez-le dans l'environnement :
#      make install SYSTEM_SITE=1      (sur un dossier neuf, ou apres make distclean)
#
#  Variables (surchargeables : make run N=20 SENS=traction CP=0) :
#      N         carres par cote du maillage (defaut 40 : 1681 noeuds, 3200 elements)
#      SENS      compression (fleches de l'enonce, defaut) ou traction
#      CP        1 : lambda* de contraintes planes (defaut) ; 0 : lambda et mu tels quels
#      OUT       dossier des resultats (defaut : ../resultats)
#      PARAVIEW  commande de ParaView (defaut : paraview)
#      PVBATCH   commande pvbatch pour l'export (defaut : detectee ; ex. PVBATCH="xvfb-run -a pvbatch")
# =============================================================================

PYTHON3     ?= python3
VENV        ?= .venv
SYSTEM_SITE ?= 0
OUT         ?= ../resultats
N           ?= 40
SENS        ?= compression
CP          ?= 1
PARAVIEW    ?= paraview
# pvbatch : dans le PATH, sinon a cote de l'executable paraview
PARAVIEW_BIN := $(shell command -v $(firstword $(PARAVIEW)) 2>/dev/null)
PVBATCH     ?= $(if $(shell command -v pvbatch 2>/dev/null),pvbatch,$(if $(PARAVIEW_BIN),$(dir $(realpath $(PARAVIEW_BIN)))pvbatch,pvbatch))
AMPLI       ?= 5
VERSION_MAKEFILE := 4

ifeq ($(OS),Windows_NT)
  PY := $(VENV)/Scripts/python.exe
else
  PY := $(VENV)/bin/python
endif
STAMP := $(VENV)/.paquets_installes
NPZ   := $(OUT)/donnees.npz
VTU1  := $(OUT)/plaque_lambda_mu_4.8.vtu
VTU2  := $(OUT)/plaque_lambda_mu_20.vtu

ifeq ($(CP),0)
  OPT_CP := --sans-correction-cp
endif
ifeq ($(SYSTEM_SITE),1)
  OPT_VENV := --system-site-packages
endif

.DEFAULT_GOAL := help
.NOTPARALLEL:
.PHONY: help venv install check run verif figure gif paraview paraview-comparaison paraview-brut paraview-export gif-interface all demo clean distclean

help: ## Affiche cette aide
	@echo "TP FEM IV : plaque en elasticite plane (GetFEM -> ParaView)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  make %-22s %s\n", $$1, $$2}'
	@echo ""
	@echo "Variables : N=$(N) SENS=$(SENS) CP=$(CP) OUT=$(OUT) SYSTEM_SITE=$(SYSTEM_SITE) PARAVIEW=$(PARAVIEW) PVBATCH=$(PVBATCH)"
	@echo "Makefile version $(VERSION_MAKEFILE)"

# ---------------------------------------------------------------- environnement
$(PY):
	@command -v $(PYTHON3) >/dev/null 2>&1 || { echo "python3 introuvable"; exit 1; }
	$(PYTHON3) -m venv $(OPT_VENV) $(VENV) || { echo "Creation du venv impossible (Debian/Ubuntu : sudo apt install python3-venv)"; exit 1; }
	@echo "Environnement virtuel cree : $(VENV)"

venv: $(PY) ## Cree l'environnement virtuel (SYSTEM_SITE=1 pour reutiliser un GetFEM deja installe)

$(STAMP): requirements.txt $(PY)
	-$(PY) -m pip install --quiet --upgrade pip
	$(PY) -m pip install -r requirements.txt
	@$(PY) -c "import numpy, scipy, matplotlib, PIL, getfem" || { echo "Import impossible : GetFEM absent ? (essayez make distclean puis make install SYSTEM_SITE=1)"; exit 1; }
	@touch $@
	@echo "Paquets installes et importables."

install: $(STAMP) ## Installe les paquets : numpy, scipy, matplotlib, pillow, getfem

check: $(STAMP) ## Affiche les versions installees
	@$(PY) -c "import sys, numpy, scipy, matplotlib, PIL, getfem; print('Python', sys.version.split()[0], '| numpy', numpy.__version__, '| scipy', scipy.__version__, '| matplotlib', matplotlib.__version__, '| pillow', PIL.__version__, '| getfem OK')"

# ---------------------------------------------------------------- calcul et exploitation
run: $(STAMP) ## Simulation GetFEM : affiche noeuds/elements, ecrit les VTU (N, SENS, CP)
	$(PY) plaque_elasticite_getfem.py --n $(N) --sens $(SENS) $(OPT_CP) --sortie $(OUT)

$(NPZ):
	$(MAKE) run

$(VTU1):
	$(MAKE) run

$(VTU2): $(VTU1)

verif: $(NPZ) ## Compare GetFEM a un assemblage NumPy independant (ecart ~1e-14)
	$(PY) verif_numpy.py $(NPZ)

figure: $(NPZ) ## Figure de comparaison des deux materiaux (comparaison.png)
	$(PY) figure_comparaison.py $(NPZ) $(OUT)/comparaison.png

gif: $(NPZ) ## Animation GIF de la mise en charge (animation.gif)
	$(PY) animation_gif.py $(NPZ) $(OUT)/animation.gif

# ---------------------------------------------------------------- ParaView
paraview: $(VTU1) $(VTU2) ## Ouvre ParaView : plaques deformees, colorees par |u|, cote a cote
	@command -v $(PARAVIEW) >/dev/null 2>&1 || { echo "ParaView introuvable. Installez-le ou : make paraview PARAVIEW=/chemin/vers/paraview"; exit 1; }
	TP4_VTU1="$(abspath $(VTU1))" TP4_VTU2="$(abspath $(VTU2))" TP4_AMPLI=$(AMPLI) $(PARAVIEW) --script="$(abspath ouvrir_paraview.py)" &

paraview-comparaison: paraview ## Alias de paraview

paraview-brut: $(VTU1) $(VTU2) ## Ouvre les deux VTU sans reglage (plaques grises et superposees)
	@command -v $(PARAVIEW) >/dev/null 2>&1 || { echo "ParaView introuvable. Installez-le ou : make paraview-brut PARAVIEW=/chemin/vers/paraview"; exit 1; }
	$(PARAVIEW) $(VTU1) $(VTU2) &

paraview-export: $(VTU1) $(VTU2) $(STAMP) ## Export par ParaView sans interface : PNG, etat .pvsm, GIF (dossier OUT/paraview)
	@command -v $(firstword $(PVBATCH)) >/dev/null 2>&1 || { echo "pvbatch introuvable (installe avec ParaView). Essayez : make paraview-export PVBATCH=/chemin/vers/pvbatch"; exit 1; }
	@mkdir -p "$(OUT)/paraview"
	TP4_VTU1="$(abspath $(VTU1))" TP4_VTU2="$(abspath $(VTU2))" TP4_AMPLI=$(AMPLI) TP4_EXPORT="$(abspath $(OUT))/paraview" $(PVBATCH) "$(abspath ouvrir_paraview.py)"
	$(PY) assembler_gif.py "$(OUT)/paraview/images_animation" "$(OUT)/paraview/animation_paraview.gif"
	@echo "Exports ParaView dans $(OUT)/paraview : paraview_deplacement.png, paraview_von_mises.png, etat_paraview.pvsm, animation_paraview.gif"

# Enregistrement d'ecran de l'interface -> GIF (necessite ffmpeg). Reglages facultatifs :
#   DEBUT=secondes (debut a garder), DUREE=secondes, RECADRAGE=largeur:hauteur:x:y (zone a garder, en pixels),
#   LARGEUR=pixels, FPS=images par seconde
gif-interface: $(STAMP) ## GIF de l'interface ParaView : make gif-interface VIDEO=enregistrement.webm
	@test -n "$(VIDEO)" || { echo "Indiquez l'enregistrement : make gif-interface VIDEO=chemin/video.webm"; exit 1; }
	@mkdir -p "$(OUT)/paraview"
	$(PY) video_vers_gif.py "$(VIDEO)" "$(OUT)/paraview/animation_interface.gif" $(if $(DEBUT),--debut $(DEBUT)) $(if $(DUREE),--duree $(DUREE)) $(if $(RECADRAGE),--recadrage $(RECADRAGE)) $(if $(LARGEUR),--largeur $(LARGEUR)) $(if $(FPS),--fps $(FPS))

# ---------------------------------------------------------------- enchainements
all: install run verif figure gif ## Tout enchaine : install, run, verif, figure, gif

demo: all paraview ## all, puis ouverture dans ParaView

clean: ## Supprime le dossier des resultats
	@case "$(OUT)" in ""|"/"|"."|"..") echo "OUT invalide : $(OUT)"; exit 1;; esac
	rm -rf "$(OUT)"

distclean: clean ## Supprime aussi l'environnement virtuel
	@case "$(VENV)" in ""|"/"|"."|"..") echo "VENV invalide : $(VENV)"; exit 1;; esac
	rm -rf "$(VENV)"
