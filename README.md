# MotoConso
Suivi de la consommation de carburant des motos, avec Django et Kivy.

## Lancer le projet

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt kivy
    python manage.py migrate
    python manage.py runserver
    python mobile/main.py   # dans un second terminal, venv activé
