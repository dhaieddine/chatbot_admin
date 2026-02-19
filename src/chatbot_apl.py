"""
chatbot.py
----------
Chatbot de recherche de communes avec fuzzy matching.
Étape 0 → refactorisé en classe propre, testable et extensible.
"""

import pandas as pd
from difflib import get_close_matches


class ChatbotCommunes:
    """
    Chatbot console pour rechercher la zone APL d'une commune.

    Usage:
        bot = ChatbotCommunes("data/Zone123.json")
        result = bot.rechercher("Paris")
        print(result["message"])
    """

    def __init__(self, json_path: str):
        """
        Initialise le chatbot en chargeant et indexant les données.

        Args:
            json_path: Chemin vers le fichier Zone123.json
        """
        self.json_path = json_path
        self.communes_dict = {}  # clé: nom en minuscules, valeur: dict commune
        self._charger_donnees()

    # ------------------------------------------------------------------
    # Chargement des données
    # ------------------------------------------------------------------

    def _charger_donnees(self) -> None:
        """Charge le JSON et construit le dictionnaire de recherche."""
        try:
            df = pd.read_json(self.json_path)
            df = pd.json_normalize(df["zone123"])
            self.communes_dict = {
                row["nomCommune"].lower(): row.to_dict()
                for _, row in df.iterrows()
            }
            print(f"✅ {len(self.communes_dict)} communes chargées.")
        except FileNotFoundError:
            print(f"❌ Fichier introuvable : {self.json_path}")
            raise
        except KeyError as e:
            print(f"❌ Clé manquante dans le JSON : {e}")
            raise

    # ------------------------------------------------------------------
    # Recherche
    # ------------------------------------------------------------------

    def rechercher(self, nom_commune: str) -> dict:
        """
        Cherche une commune et retourne un résultat structuré.

        Args:
            nom_commune: Nom saisi par l'utilisateur

        Returns:
            dict avec les clés :
                - "statut"  : "trouvé" | "suggestion" | "inconnu" | "vide"
                - "message" : Texte à afficher à l'utilisateur
                - "data"    : dict de la commune si trouvée, sinon None
                - "suggestion" : nom suggéré si fuzzy match, sinon None
        """
        nom = nom_commune.strip().lower()

        # Entrée vide
        if not nom:
            return {
                "statut": "vide",
                "message": "⚠️  Merci d'entrer un nom de commune.",
                "data": None,
                "suggestion": None,
            }

        # Correspondance exacte
        if nom in self.communes_dict:
            info = self.communes_dict[nom]
            message = (
                f"✅ La commune {info['nomCommune']} "
                f"(code INSEE {info['codeInsee']}) "
                f"est en zone {info['zone']}."
            )
            return {
                "statut": "trouvé",
                "message": message,
                "data": info,
                "suggestion": None,
            }

        # Fuzzy matching
        suggestions = get_close_matches(
            nom, self.communes_dict.keys(), n=1, cutoff=0.6
        )
        if suggestions:
            suggestion = suggestions[0]
            message = (
                f"❓ Commune '{nom_commune}' non trouvée. "
                f"Vouliez-vous dire '{suggestion.title()}' ?"
            )
            return {
                "statut": "suggestion",
                "message": message,
                "data": None,
                "suggestion": suggestion,
            }

        # Rien trouvé
        return {
            "statut": "inconnu",
            "message": (
                f"❌ Commune '{nom_commune}' introuvable. "
                f"Vérifiez l'orthographe ou essayez un nom approchant."
            ),
            "data": None,
            "suggestion": None,
        }

    def confirmer_suggestion(self, suggestion: str) -> dict:
        """
        Valide et retourne la commune suggérée.

        Args:
            suggestion: Nom en minuscules issu du fuzzy match

        Returns:
            Même format que rechercher()
        """
        return self.rechercher(suggestion)

    # ------------------------------------------------------------------
    # Statistiques
    # ------------------------------------------------------------------

    def stats(self) -> dict:
        """Retourne des statistiques sur les données chargées."""
        if not self.communes_dict:
            return {}

        zones = {}
        for commune in self.communes_dict.values():
            zone = commune.get("zone", "Inconnue")
            zones[zone] = zones.get(zone, 0) + 1

        return {
            "total_communes": len(self.communes_dict),
            "repartition_zones": zones,
        }

    # ------------------------------------------------------------------
    # Interface console
    # ------------------------------------------------------------------

    def lancer_console(self) -> None:
        """
        Lance la boucle interactive en console.
        Point d'entrée principal pour l'usage en terminal.
        """
        print("\n" + "=" * 55)
        print("  🏙️  Chatbot Zones APL – Assistant Administratif")
        print("=" * 55)
        print("  Tape 'stats' pour voir les statistiques.")
        print("  Tape 'quit' pour quitter.")
        print("=" * 55 + "\n")

        while True:
            try:
                saisie = input("📍 Commune : ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n\nAu revoir ! 👋")
                break

            if saisie.lower() == "quit":
                print("Au revoir ! 👋")
                break

            if saisie.lower() == "stats":
                s = self.stats()
                print(f"\n📊 Total : {s['total_communes']} communes")
                for zone, count in sorted(s["repartition_zones"].items()):
                    print(f"   Zone {zone} : {count} communes")
                print()
                continue

            resultat = self.rechercher(saisie)
            print(f"\n{resultat['message']}")

            # Proposer de confirmer la suggestion
            if resultat["statut"] == "suggestion":
                confirm = input(
                    f"   ↳ Confirmer '{resultat['suggestion'].title()}' ? (o/n) : "
                ).strip().lower()
                if confirm == "o":
                    r = self.confirmer_suggestion(resultat["suggestion"])
                    print(f"   {r['message']}")

            print()