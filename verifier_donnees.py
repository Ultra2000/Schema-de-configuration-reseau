"""Vérifie la cohérence d'un réseau décrit dans reseau.json."""

import json
import sys
import ipaddress


# Lit le fichier reseau.json et vérifie son format.
def lire_reseau(chemin):
    """Charge le fichier JSON."""
    try:
        with open(chemin, encoding="utf-8") as fichier:
            reseau = json.load(fichier)
    except FileNotFoundError:
        print(f"ERREUR : fichier introuvable : {chemin}")
        return None
    except json.JSONDecodeError as erreur:
        print(f"ERREUR : JSON invalide : {erreur}")
        return None

    if not isinstance(reseau, dict):
        print("ERREUR : le contenu JSON doit être un objet.")
        return None

    if not isinstance(reseau.get("machines"), dict):
        print("ERREUR : champ 'machines' absent ou invalide.")
        return None

    return reseau


# Vérifie le réseau et renvoie la liste des erreurs et des avertissements.
def verifier_reseau(reseau):
    """Effectue les contrôles de cohérence du réseau."""

    erreurs = []
    avertissements = []
    machines = reseau["machines"]

    interfaces = {}
    adresses = {}
    sous_reseaux = set()

    # 1. Vérification des interfaces et des adresses IP
    for nom_machine, machine in machines.items():

        if not isinstance(machine, dict):
            erreurs.append(f"{nom_machine} : données machine invalides.")
            continue

        interfaces[nom_machine] = {}

        for interface in machine.get("interfaces", []):
            nom_interface = interface.get("nom")

            # Interface sans nom
            if not nom_interface:
                erreurs.append(
                    f"{nom_machine} : interface sans nom."
                )
                continue

            # Interface déclarée deux fois
            if nom_interface in interfaces[nom_machine]:
                erreurs.append(
                    f"{nom_machine} : interface {nom_interface} "
                    "déclarée plusieurs fois."
                )
                continue

            ip = interface.get("ip")

            # Interface sans IP : normal pour un switch, avertissement sinon
            if not ip:
                if machine.get("type") != "bridge":
                    avertissements.append(
                        f"{nom_machine}:{nom_interface} : interface sans adresse IP."
                    )
                interfaces[nom_machine][nom_interface] = {
                    "ip": None,
                    "reseau": None,
                    "donnees": interface
                }
                continue

            # Adresse sans masque
            if not isinstance(ip, str) or "/" not in ip:
                erreurs.append(
                    f"{nom_machine}:{nom_interface} : "
                    f"adresse IP sans masque ou mal formée ({ip})."
                )
                interfaces[nom_machine][nom_interface] = {
                    "ip": None,
                    "reseau": None,
                    "donnees": interface
                }
                continue

            # Adresse IP ou masque invalide
            try:
                adresse = ipaddress.ip_interface(ip)

                if adresse.version != 4:
                    raise ValueError("IPv4 uniquement")

                reseau_ip = adresse.network

            except ValueError:
                erreurs.append(
                    f"{nom_machine}:{nom_interface} : "
                    f"adresse IP ou masque invalide ({ip})."
                )
                interfaces[nom_machine][nom_interface] = {
                    "ip": None,
                    "reseau": None,
                    "donnees": interface
                }
                continue

            # Adresses interdites (0.0.0.0, loopback, multicast, broadcast général)
            probleme = None
            if adresse.ip.is_unspecified:
                probleme = "adresse 0.0.0.0 interdite sur une interface"
            elif adresse.ip.is_loopback:
                probleme = "adresse de loopback interdite sur un lien"
            elif adresse.ip.is_multicast:
                probleme = "adresse multicast interdite sur une interface"
            elif str(adresse.ip) == "255.255.255.255":
                probleme = "adresse de broadcast général interdite"

            if probleme:
                erreurs.append(
                    f"{nom_machine}:{nom_interface} : {probleme} ({ip})."
                )
                interfaces[nom_machine][nom_interface] = {
                    "ip": None,
                    "reseau": None,
                    "donnees": interface
                }
                continue

            # Adresse réseau ou de broadcast (sauf en /31 et /32)
            if reseau_ip.prefixlen < 31:

                if adresse.ip == reseau_ip.network_address:
                    erreurs.append(
                        f"{nom_machine}:{nom_interface} : "
                        f"{ip} est une adresse réseau."
                    )

                if adresse.ip == reseau_ip.broadcast_address:
                    erreurs.append(
                        f"{nom_machine}:{nom_interface} : "
                        f"{ip} est une adresse de broadcast."
                    )

            # IP en double dans le réseau
            adresse_str = str(adresse.ip)

            if adresse_str in adresses:
                autre = adresses[adresse_str]
                erreurs.append(
                    f"IP dupliquée {adresse_str} : "
                    f"{autre} et {nom_machine}:{nom_interface}."
                )
            else:
                adresses[adresse_str] = (
                    f"{nom_machine}:{nom_interface}"
                )

            sous_reseaux.add(reseau_ip)

            interfaces[nom_machine][nom_interface] = {
                "ip": adresse,
                "reseau": reseau_ip,
                "donnees": interface
            }

    # 2. Vérification des liens entre machines
    liens_verifies = set()

    for nom_machine, machine in machines.items():

        for nom_interface, infos in interfaces.get(
            nom_machine, {}
        ).items():

            interface = infos["donnees"]

            for voisin in interface.get("voisins", []):

                try:
                    machine_voisine, interface_voisine = voisin.split(":", 1)
                except ValueError:
                    erreurs.append(
                        f"{nom_machine}:{nom_interface} : "
                        f"format de voisin invalide ({voisin})."
                    )
                    continue

                identifiant = tuple(sorted([
                    f"{nom_machine}:{nom_interface}",
                    f"{machine_voisine}:{interface_voisine}"
                ]))

                # Lien déjà vérifié depuis l'autre machine
                if identifiant in liens_verifies:
                    continue

                liens_verifies.add(identifiant)

                # Machine voisine inconnue
                if machine_voisine not in machines:
                    erreurs.append(
                        f"{nom_machine}:{nom_interface} : "
                        f"machine voisine inconnue ({machine_voisine})."
                    )
                    continue

                infos_voisin = interfaces.get(
                    machine_voisine, {}
                ).get(interface_voisine)

                # Interface voisine inexistante
                if infos_voisin is None:
                    erreurs.append(
                        f"{nom_machine}:{nom_interface} : "
                        f"interface voisine inexistante "
                        f"({voisin})."
                    )
                    continue

                reseau_local = infos["reseau"]
                reseau_distant = infos_voisin["reseau"]

                if reseau_local is None or reseau_distant is None:
                    continue

                # Les deux bouts du lien ne sont pas dans le même sous-réseau
                if reseau_local != reseau_distant:
                    erreurs.append(
                        f"Lien {nom_machine}:{nom_interface} "
                        f"<-> {voisin} : les interfaces ne sont "
                        "pas dans le même sous-réseau "
                        f"({reseau_local} / {reseau_distant})."
                    )

    # 3. Vérification des routes
    routes_par_machine = {}

    for nom_machine, machine in machines.items():

        routes = machine.get("routes", [])
        routes_par_machine[nom_machine] = []

        for route in routes:

            destination = route.get("destination")
            passerelle = route.get("passerelle")
            nom_interface = route.get("interface")

            # Destination de route invalide
            try:
                reseau_destination = ipaddress.ip_network(
                    destination, strict=False
                )

                if reseau_destination.version != 4:
                    raise ValueError("IPv4 uniquement")

            except (ValueError, TypeError):
                erreurs.append(
                    f"{nom_machine} : destination de route "
                    f"invalide ({destination})."
                )
                continue

            # Destination écrite avec des bits d'hôte (avertissement)
            if str(reseau_destination) != destination:
                avertissements.append(
                    f"{nom_machine} : route {destination} écrite avec des "
                    f"bits d'hôte, comprise comme {reseau_destination}."
                )

            routes_par_machine[nom_machine].append(
                reseau_destination
            )

            # Pas d'interface de sortie : passerelle injoignable
            if not nom_interface:
                if passerelle is not None:
                    reseaux_machine = ", ".join(
                        str(infos["reseau"])
                        for infos in interfaces.get(nom_machine, {}).values()
                        if infos["reseau"] is not None
                    ) or "aucun"
                    erreurs.append(
                        f"{nom_machine} : route vers {destination}, "
                        f"passerelle {passerelle} injoignable, aucune "
                        "interface dans son sous-réseau (réseaux de la "
                        f"machine : {reseaux_machine})."
                    )
                else:
                    erreurs.append(
                        f"{nom_machine} : interface de sortie "
                        f"absente pour la route {destination}."
                    )
                continue

            infos_interface = interfaces.get(
                nom_machine, {}
            ).get(nom_interface)

            # Interface de sortie inexistante
            if infos_interface is None:
                erreurs.append(
                    f"{nom_machine} : route vers {destination}, "
                    f"interface inexistante ({nom_interface})."
                )
                continue

            if passerelle is not None:

                # Passerelle invalide
                try:
                    ip_passerelle = ipaddress.ip_address(
                        passerelle
                    )

                    if ip_passerelle.version != 4:
                        raise ValueError("IPv4 uniquement")

                except ValueError:
                    erreurs.append(
                        f"{nom_machine}:{nom_interface} : "
                        f"passerelle invalide ({passerelle})."
                    )
                    continue

                reseau_interface = infos_interface["reseau"]

                if reseau_interface is not None:
                    # Passerelle hors du sous-réseau de l'interface
                    if ip_passerelle not in reseau_interface:
                        erreurs.append(
                            f"{nom_machine}:{nom_interface} : "
                            f"passerelle {passerelle} non joignable "
                            f"directement (interface dans "
                            f"{reseau_interface})."
                        )

                    # Passerelle égale à l'adresse de la machine
                    elif ip_passerelle == infos_interface["ip"].ip:
                        erreurs.append(
                            f"{nom_machine}:{nom_interface} : la passerelle "
                            f"{passerelle} est l'adresse de la machine elle-même."
                        )

                    # Passerelle attribuée à aucune machine
                    elif str(ip_passerelle) not in adresses:
                        erreurs.append(
                            f"{nom_machine}:{nom_interface} : passerelle "
                            f"{passerelle} (route vers {destination}) "
                            "attribuée à aucune machine du réseau."
                        )

    # 4. Vérification des tables de routage (routes de retour)

    # Réseaux où se trouve au moins une machine qui n'est pas un routeur
    # (PC, serveur). Les autres sont des liens de transit entre routeurs.
    reseaux_avec_machines = {
        infos["reseau"]
        for nom_machine, machine in machines.items()
        if isinstance(machine, dict) and machine.get("type") != "router"
        for infos in interfaces.get(nom_machine, {}).values()
        if infos["reseau"] is not None
    }

    for nom_machine, machine in machines.items():

        if not isinstance(machine, dict) or machine.get("type") == "bridge":
            continue

        reseaux_directs = {
            infos["reseau"]
            for infos in interfaces.get(nom_machine, {}).values()
            if infos["reseau"] is not None
        }

        if not reseaux_directs:
            continue

        for reseau in sorted(sous_reseaux):

            if reseau in reseaux_directs:
                continue

            route_trouvee = any(
                reseau.subnet_of(route)
                for route in routes_par_machine[nom_machine]
            )

            # Pas de route : erreur pour un routeur vers un réseau qui contient
            # des machines, avertissement sinon (lien de transit, PC, serveur)
            if not route_trouvee:
                if (machine.get("type") == "router"
                        and reseau in reseaux_avec_machines):
                    erreurs.append(
                        f"{nom_machine} : aucune route vers "
                        f"le réseau {reseau} (réseau distant "
                        "potentiellement inaccessible)."
                    )

                else:
                    avertissements.append(
                        f"{nom_machine} : aucune route vers "
                        f"le réseau {reseau}."
                    )

    return erreurs, avertissements


# Lance la vérification et renvoie 1 en cas d'erreur, 0 sinon.
def main():

    if len(sys.argv) != 2:
        print(
            "Utilisation : python verifier_donnees.py reseau.json"
        )
        sys.exit(1)

    reseau = lire_reseau(sys.argv[1])

    if reseau is None:
        sys.exit(1)

    erreurs, avertissements = verifier_reseau(reseau)

    if avertissements:
        print("\nAVERTISSEMENTS (non bloquants) :\n")

        for avertissement in avertissements:
            print(f"- {avertissement}")

    if erreurs:
        print("\nERREURS DE CONFIGURATION :\n")

        for erreur in erreurs:
            print(f"- {erreur}")

        print(f"\n{len(erreurs)} erreur(s) détectée(s).")
        sys.exit(1)

    print("\nConfiguration réseau valide !")
    sys.exit(0)


if __name__ == "__main__":
    main()