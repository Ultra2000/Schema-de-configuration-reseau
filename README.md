# Générateur de schémas de configuration réseau

**Groupe : SWEAT-POTATO**

**Membres :**
- Ludolphe SAGBO
- Fréjus BOURAIMA
- Rayan BOUDJEMAI
- Amsétou DIARRA

Le programme génère automatiquement le schéma d'un réseau à partir d'un fichier qui décrit ses machines, leurs interfaces, leurs adresses IP et leurs routes. Le réseau est décrit au format de l'outil netlab ; le programme vérifie la configuration, calcule les sous-réseaux et produit une image PNG où figurent les équipements, les adresses et les tables de routage des routeurs.


---

## Installation

Prérequis :

- Python 3.10 ou plus récent ;
- Graphviz, pour la commande `dot` :
  - Linux : `sudo apt install graphviz`
  - Windows : installeur sur graphviz.org, en cochant l'ajout au PATH
  - vérification : `dot -V`
- bash, pour lancer le script `generer_schema.sh` :
  - Linux : déjà installé
  - Windows : Git Bash, installé avec Git pour Windows (git-scm.com) ; bash se trouve alors dans `C:\Program Files\Git\bin\bash.exe`

Installation des dépendances Python :

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux : source .venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

Le réseau à dessiner est décrit dans `network_config.yml`. Le schéma est généré par le script `generer_schema.sh`, qui prend en argument le fichier YAML à dessiner.

L'environnement virtuel doit être activé **avant** de lancer le script : `netlab` n'est installé que dans `.venv`, et sans activation le script s'arrête sur `netlab: command not found`.

Sous Windows (PowerShell), depuis la racine du projet :

```powershell
.venv\Scripts\Activate.ps1
& "C:\Program Files\Git\bin\bash.exe" generer_schema.sh network_config.yml
```

Il faut appeler bash par son chemin complet : `bash` n'est en général pas dans le PATH de PowerShell, et taper `.\generer_schema.sh` ouvre le script dans une fenêtre Git Bash séparée qui se ferme aussitôt, sans rien produire.

Sous Linux :

```bash
source .venv/bin/activate
chmod +x generer_schema.sh      # une seule fois
./generer_schema.sh network_config.yml
```

L'image est écrite dans `build/schema.png`. Le titre du schéma est le nom du fichier YAML, sans l'extension. Pour dessiner un autre réseau, il suffit de passer un autre fichier :

```bash
./generer_schema.sh exemples/reseau_pme.yml
```

Le script s'arrête à la première étape qui échoue, en particulier si `verifier_donnees.py` trouve des erreurs. La dernière ligne affichée est alors un message d'erreur, et non `Schema genere : build/schema.png`.

Trois réseaux d'exemple sont fournis dans `exemples/` : `trois_machines.yml` (deux PC et un routeur), `reseau_multisite.yml` (trois routeurs, un switch, un réseau découpé en sous-réseaux) et `reseau_pme.yml` (deux switchs, deux serveurs, un accès Internet).

Sous Windows, netlab affiche un avertissement `[WARNING] stats` sans conséquence sur le résultat.

### Règles d'écriture du fichier YAML

- nommer chaque interface avec `ifname` ;
- mettre `loopback: False` sur chaque routeur ;
- déclarer une route par défaut sur chaque PC et chaque serveur ;
- marquer les serveurs avec `equipement: serveur` (voir `exemples/reseau_pme.yml`).

---

## Bibliothèques et outils utilisés

### Modules de la bibliothèque standard

| Module | Utilisation | Documentation |
|---|---|---|
| `ipaddress` | calcul des sous-réseaux, contrôle des adresses, des masques et des passerelles | [documentation](https://docs.python.org/3/library/ipaddress.html) |
| `json` | lecture et écriture des fichiers intermédiaires `reseau.json` et `topologie.json` | [documentation](https://docs.python.org/3/library/json.html) |
| `sys` | arguments de la ligne de commande et codes de sortie | [documentation](https://docs.python.org/3/library/sys.html) |
| `html` | échappement des textes placés dans les étiquettes Graphviz | [documentation](https://docs.python.org/3/library/html.html) |
| `pathlib` | chemins des fichiers et des icônes, compatibles Windows et Linux | [documentation](https://docs.python.org/3/library/pathlib.html) |

### Bibliothèques tierces (`requirements.txt`)

| Bibliothèque | Utilisation | Dépendances embarquées | Documentation |
|---|---|---|---|
| `networklab` 26.10 (netlab) | lecture et première validation du fichier de topologie | 19 paquets (dont Jinja2, netaddr, requests, rich). Version figée, car le format de sa sortie peut changer d'une version à l'autre | [documentation](https://netlab.tools/) |
| `PyYAML` | lecture de la sortie de netlab | aucune ; déjà installé par netlab, mais déclaré car nos scripts l'importent directement | [documentation](https://pyyaml.org/wiki/PyYAMLDocumentation) |

### Outils externes

| Outil | Utilisation | Documentation |
|---|---|---|
| `netlab create` | transforme la topologie YAML en une description complète de chaque machine | [documentation](https://netlab.tools/netlab/create) |
| `dot` (Graphviz) | transforme le fichier DOT en image ; testé avec la version 16.1.1 | [documentation](https://graphviz.org/documentation/) |
| bash (Git Bash sous Windows) | exécute `generer_schema.sh`, qui enchaîne les étapes | [documentation](https://www.gnu.org/software/bash/manual/) |

### Briques envisagées au rendu 1 et abandonnées

| Brique | Raison |
|---|---|
| `dataclasses` | les données circulent sous forme de fichiers JSON et de dictionnaires, sans programmation objet |
| NetworkX | l'analyse nécessaire (sous-réseaux, liens) se fait avec `ipaddress` ; une dépendance de moins |
| module Python `graphviz` | le fichier DOT est écrit directement en texte ; seule la commande `dot` est nécessaire |
| `tkinter` | pas d'interface graphique réalisée |
| `subprocess` + `concurrent.futures` pour le ping, `psutil` | la découverte du réseau local n'a pas été réalisée |

Nous avons aussi étudié deux alternatives à netlab : **NetJSON** ([documentation](https://netjson.org/)) (sa bibliothèque Python ne vérifie que la forme des données : une adresse de broadcast ou une IP en double sont acceptées) et **nwdiag** ([documentation](http://blockdiag.com/en/nwdiag/)) (plus maintenu depuis 2021, il plante avec les versions actuelles de Python, setuptools et Pillow).

---

## Fonctionnalités

### Annoncées au rendu 1 et réalisées

| # | Fonctionnalité | Réalisation |
|---|---|---|
| 2 | Format du fichier de configuration | format netlab (YAML) au lieu de notre propre format JSON, suite au retour sur le rendu 1 ; les adresses s'écrivent en notation CIDR (`/24`) |
| 3 | Chargement du fichier | `netlab create` puis `extraire_donnees.py` |
| 4 | Validation des données | netlab (adresses invalides, broadcast, IP en double sur un lien, machine inconnue) puis `verifier_donnees.py` (IP en double sur deux liens, extrémités d'un lien dans deux sous-réseaux, passerelle injoignable, interface de sortie inexistante, routeur sans route vers un réseau qui contient des machines) |
| 5 | Analyse de topologie | `construire_topologie.py` : sous-réseaux, liens logiques et liens physiques |
| 6 | Génération du schéma | `generer_dot.py` |
| 7 | Export de l'image | PNG (`build/schema.png`) |
| 8 | Interface en ligne de commande | script bash `generer_schema.sh` (au lieu de `main.py` annoncé au rendu 1) |

### Annoncées au rendu 1 et réalisées autrement ou en partie

| # | Fonctionnalité | Ce qui a été fait |
|---|---|---|
| 1 | Modèle de données (classes) | remplacé par des fichiers JSON au format fixé entre les étapes, et les machines sont déclarées dans le fichier de topologie (`network_config.yml`) ; pas de classes, suite au conseil de privilégier le scripting à la programmation objet |
| 9 | Détection des conflits d'adresses IP | la détection est faite dans `verifier_donnees.py` ; la coloration en rouge des interfaces en conflit n'a pas été réalisée, car le programme s'arrête avant de dessiner une configuration invalide |
| 10 | Détection des erreurs de routage | passerelle injoignable, interface de sortie inexistante et routeur sans route vers un réseau qui contient des machines sont détectés (l'absence de route vers un lien entre routeurs n'est qu'un avertissement) ; la détection des boucles de routage n'a pas été réalisée, faute de temps |
| 11 | Icônes et couleurs selon le type de machine | icônes PC, serveur, routeur et switch dessinées par nous ; la légende n'a pas été réalisée, faute de temps, les icônes étant explicites |
| 12 | Organisation du schéma | les machines sont regroupées autour de leur sous-réseau et le schéma suit le chemin réseau de gauche à droite (parcours en largeur) ; le choix du type de disposition en option n'a pas été réalisé, la disposition actuelle convenant à tous nos exemples |

### Annoncées au rendu 1 et non réalisées

| # | Fonctionnalité | Justification |
|---|---|---|
| 13 | Détails d'une machine au survol (SVG) | manque de temps ; les informations principales (interfaces, IP, tables de routage) sont déjà affichées directement sur le schéma |
| 14 | Schéma du réseau local de la machine | trop ambitieux pour le temps disponible : découverte des machines par ping ou ARP, commandes différentes entre Linux et Windows, droits administrateur pour un scan ARP ; nous avons préféré consolider la chaîne principale |
| 15 | Interface graphique | abandonnée : le programme est pensé comme une chaîne de scripts, et `tkinter`, envisagé au départ, a été déconseillé |

### Nouvelles fonctionnalités, non prévues au rendu 1

- **Format netlab** : utilisation d'un format de description de réseau existant, et de netlab pour le lire et en faire une première validation.
- **Tables de routage sur le schéma** : chaque routeur affiche ses routes (destination, passerelle, interface de sortie).
- **Distinction PC / serveur** : netlab ne différencie pas les deux ; un attribut `equipement: serveur` déclaré dans la topologie permet d'afficher l'icône serveur.
- **Gestion des switchs** : netlab ajoute une interface virtuelle `vlan1` aux switchs et liste comme voisins d'un PC tous les membres de son réseau ; ces informations sont filtrées pour ne pas dessiner de câbles qui n'existent pas.
- **Liens physiques et liens logiques** : la topologie distingue les câbles déclarés des relations déduites des sous-réseaux.
- **Tests sur les topologies officielles de netlab** ([ipspace/netlab-examples](https://github.com/ipspace/netlab-examples)) : sur les 83 topologies acceptées par netlab 26.10, 79 produisent un schéma.

---

## Structure du code

```
Schema-de-configuration-reseau/
├── generer_schema.sh         point d'entrée : enchaîne toutes les étapes
├── extraire_donnees.py       étape 1 : sortie de netlab -> reseau.json
├── verifier_donnees.py       étape 2 : contrôle de reseau.json
├── construire_topologie.py   étape 3 : reseau.json -> topologie.json
├── generer_dot.py            étape 4 : topologie.json -> fichier DOT
├── network_config.yml        réseau à dessiner (format netlab)
├── exemples/                 réseaux de test
├── icones/                   icônes PNG et leurs sources SVG
├── build/                    fichiers générés (non versionné)
├── requirements.txt
└── membres.csv
```

Le programme est une chaîne de scripts indépendants qui communiquent par fichiers :

```
network_config.yml ─► netlab create ─► build/nodes.yml
   ─► extraire_donnees.py     ─► build/reseau.json
   ─► verifier_donnees.py        (arrêt si erreur)
   ─► construire_topologie.py ─► build/topologie.json
   ─► generer_dot.py          ─► build/schema.dot
   ─► dot                     ─► build/schema.png
```

Chaque script peut être lancé seul, ce qui permet de tester une étape ou d'ouvrir un fichier intermédiaire pour comprendre un problème. `generer_schema.sh` lance les étapes dans l'ordre et s'arrête à la première qui échoue.

| Fichier | Rôle |
|---|---|
| `extraire_donnees.py` | ne garde de la sortie de netlab que le type de chaque machine, ses interfaces (nom, IP, voisins) et ses routes statiques ; ignore l'interface d'administration ajoutée par netlab |
| `verifier_donnees.py` | contrôle les adresses, les liens et les routes ; affiche les erreurs avec la machine et l'interface concernées et renvoie le code 1 s'il en trouve |
| `construire_topologie.py` | calcule le sous-réseau de chaque interface, crée un nœud par machine et par sous-réseau, et les connexions logiques et physiques |
| `generer_dot.py` | écrit le texte DOT : icônes, sous-réseaux, étiquettes interface et IP, tables de routage, disposition de gauche à droite |
| `generer_schema.sh` | lance `netlab create`, puis les quatre scripts Python et `dot`, dans l'ordre ; s'arrête à la première étape qui échoue (y compris si `netlab` ou `dot` est introuvable) |


---

## Répartition du travail

| Membre | Rôle | Réalisations |
|---|---|---|
| Fréjus, Amsétou | Description du réseau et extraction des données | topologie netlab d'exemple, `extraire_donnees.py` |
| Rayan | Vérification des données | `verifier_donnees.py` |
| Ludolphe | Analyse de topologie | `construire_topologie.py` |
| Fréjus, Amsétou | Génération graphique et intégration | Fréjus : `generer_dot.py`, icônes, réseaux d'exemple, intégration et corrections des scripts (gestion des switchs dans `construire_topologie.py`), tests, README ; Amsétou : `generer_schema.sh` |

Organisation : une branche par membre, des pull requests vers `develop` pour tester l'ensemble, puis fusion dans `main` pour le rendu.

---

## Limites connues

- Un lien sans adresse IP (lien « unnumbered ») n'est pas dessiné, car le schéma passe par les sous-réseaux : le réseau peut alors apparaître en plusieurs morceaux.
- Les routeurs Juniper ne sont pas pris en charge : netlab nomme leurs interfaces différemment selon qu'il les décrit elles-mêmes (`ge-0/0/0.0`) ou comme voisines (`ge-0/0/0`).
- Un switch est représenté comme un membre de son sous-réseau, et non au centre de ses machines comme dans le câblage réel.
- Seules les routes statiques sont affichées ; les routes apprises par OSPF ou BGP ne le sont pas.
- `verifier_donnees.py` signale à tort les ports de switch, qui n'ont pas d'adresse IP, et considère comme une erreur l'absence de route vers un lien entre deux autres routeurs . `generer_schema.sh` lance toujours la vérification : si elle bloque à tort un réseau qui contient un switch, lancer les étapes à la main (voir le schéma de la chaîne dans « Structure du code ») en sautant `verifier_donnees.py`.