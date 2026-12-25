import json
from datetime import date
from kivy.app import App
from kivy.lang import Builder
from kivy.network.urlrequest import UrlRequest

API = "http://127.0.0.1:8000/api/"

KV = """
#:import C kivy.utils.get_color_from_hex
<Page@Screen>:
    canvas.before:
        Color:
            rgba: C('#173f46')
        Rectangle:
            pos: self.pos
            size: self.size
<Colonne@BoxLayout>:
    orientation: "vertical"
    padding: dp(20)
    spacing: dp(10)
<Champ@TextInput>:
    multiline: False
    write_tab: False
    size_hint_y: None
    height: dp(46)
<Bouton@Button>:
    size_hint_y: None
    height: dp(48)
    background_normal: ""
    background_color: C('#ffc21c')
    color: C('#14262b')
    bold: True
<Titre@Label>:
    font_size: sp(24)
    size_hint_y: None
    height: dp(60)

ScreenManager:
    Page:
        name: "connexion"
        Colonne:
            Titre:
                text: "MotoConso"
            Champ:
                id: nom
                hint_text: "Nom d'utilisateur"
            Champ:
                id: mdp
                hint_text: "Mot de passe"
                password: True
            Bouton:
                text: "Se connecter"
                on_release: app.entrer("connexion")
            Bouton:
                text: "Créer un compte"
                on_release: app.entrer("inscription")
            Label:
                id: msg_connexion
                text_size: self.width, None
    Page:
        name: "accueil"
        Colonne:
            Titre:
                id: total
            ScrollView:
                Label:
                    id: liste
                    size_hint_y: None
                    height: self.texture_size[1]
                    text_size: self.width, None
            Bouton:
                text: "Ajouter un trajet"
                on_release: root.current = "trajet"
            Bouton:
                text: "Ajouter une moto"
                on_release: root.current = "moto"
            Bouton:
                text: "Quitter"
                on_release: app.quitter()
    Page:
        name: "moto"
        Colonne:
            Titre:
                text: "Ma moto"
            Spinner:
                text: "Choisir une marque"
                values: ["Honda", "Yamaha", "Suzuki", "TVS", "Bajaj", "Haojue", "Kymco", "Lifan"]
                size_hint_y: None
                height: dp(46)
                on_text: marque.text = self.text if self.text in self.values else ""
            Champ:
                id: marque
                hint_text: "Marque (ou écrire ici)"
            Champ:
                id: modele
                hint_text: "Modèle"
            Champ:
                id: conso
                hint_text: "Litres aux 100 km"
            Bouton:
                text: "Enregistrer"
                on_release: app.ajouter_moto()
            Bouton:
                text: "Retour"
                on_release: root.current = "accueil"
            Label:
                id: msg_moto
    Page:
        name: "trajet"
        Colonne:
            Titre:
                text: "Nouveau trajet"
            Spinner:
                id: choix
                text: "Choisir ma moto"
                size_hint_y: None
                height: dp(46)
            Champ:
                id: jour
                hint_text: "Date (AAAA-MM-JJ)"
            Champ:
                id: distance
                hint_text: "Distance (km)"
            Champ:
                id: prix
                hint_text: "Prix d'un litre (Ar)"
            Bouton:
                text: "Calculer et enregistrer"
                on_release: app.ajouter_trajet()
            Bouton:
                text: "Retour"
                on_release: root.current = "accueil"
            Label:
                id: msg_trajet
"""


class MotoConsoApp(App):
    jeton = ""
    motos = {}

    def build(self):
        self.ecrans = Builder.load_string(KV)
        self.champ("trajet", "jour").text = date.today().isoformat()
        return self.ecrans

    def champ(self, ecran, nom):
        return self.ecrans.get_screen(ecran).ids[nom]

    def appel(self, chemin, succes, data=None):
        ecran = self.ecrans.current
        def message(texte):
            cible = self.ecrans.get_screen(ecran).ids.get("msg_" + ecran)
            if cible:
                cible.text = texte
        message("")
        UrlRequest(
            API + chemin + "/", timeout=10,
            req_body=None if data is None else json.dumps(data),
            req_headers={"Content-Type": "application/json", "X-Jeton": self.jeton},
            on_success=lambda r, res: succes(res),
            on_failure=lambda r, res: message(res.get("erreur", "Erreur") if isinstance(res, dict) else "Erreur serveur"),
            on_error=lambda r, e: message("Serveur inaccessible"))

    def entrer(self, chemin):
        def ok(res):
            self.jeton = res["jeton"]
            self.champ("connexion", "mdp").text = ""
            self.charger()
        self.appel(chemin, ok, {"nom": self.champ("connexion", "nom").text,
                               "mdp": self.champ("connexion", "mdp").text})

    def charger(self, *args):
        def ok(res):
            self.motos = {f"{m['nom']} (n°{m['id']})": m["id"] for m in res["motos"]}
            self.champ("trajet", "choix").values = list(self.motos)
            self.champ("trajet", "choix").text = next(iter(self.motos), "Ajoutez d'abord une moto")
            self.champ("accueil", "total").text = f"Ce mois : {res['total']:.0f} Ar"
            self.champ("accueil", "liste").text = "\n".join(res["trajets"]) or "Aucun trajet."
            self.ecrans.current = "accueil"
        self.appel("donnees", ok)

    def ajouter_moto(self):
        self.appel("moto", self.charger, {
            "marque": self.champ("moto", "marque").text,
            "modele": self.champ("moto", "modele").text,
            "consommation": self.champ("moto", "conso").text})

    def ajouter_trajet(self):
        self.appel("trajet", self.charger, {
            "moto": self.motos.get(self.champ("trajet", "choix").text, ""),
            "date": self.champ("trajet", "jour").text,
            "distance": self.champ("trajet", "distance").text,
            "prix_litre": self.champ("trajet", "prix").text})

    def quitter(self):
        self.jeton, self.motos = "", {}
        self.ecrans.current = "connexion"


if __name__ == "__main__":
    MotoConsoApp().run()
