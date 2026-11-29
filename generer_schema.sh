#!/bin/bash
# Utilisation : ./generer_schema.sh network_config.yml
# Resultat    : build/schema.png

if [ -z "$1" ] ; then
    echo "Utilisation : ./generer_schema.sh network_config.yml"
    exit 1
fi

mkdir -p build

# Etape 1 : netlab lit la topologie -> build/nodes.yml
netlab create -o yaml:nodes=build/nodes.yml "$1" || exit 1

# Etape 2 : extraction des donnees utiles -> build/reseau.json
python extraire_donnees.py build/nodes.yml build/reseau.json "$(basename "$1" .yml)" || exit 1

# Etape 3 : verification (on s'arrete s'il y a des erreurs)
python verifier_donnees.py build/reseau.json || exit 1

# Etape 4 : topologie
python construire_topologie.py build/reseau.json build/topologie.json || exit 1

# Etape 5 : fichier Graphviz
python generer_dot.py build/topologie.json build/schema.dot || exit 1

# Etape 6 : image PNG
dot -Tpng build/schema.dot -o build/schema.png || exit 1

echo "Schema genere : build/schema.png"