import json
from functools import wraps
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core import signing
from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import Moto, Trajet
from .views import MotoForm, TrajetForm


def lire(request):
    try:
        data = json.loads(request.body)
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def erreur(message, code=400):
    return JsonResponse({"erreur": message}, status=code)


def jeton(user):
    return signing.dumps([user.pk, user.get_session_auth_hash()], salt="api")


def protege(vue):
    @csrf_exempt
    @wraps(vue)
    def interne(request):
        try:
            pk, h = signing.loads(request.headers.get("X-Jeton", ""), salt="api", max_age=2592000)
            user = get_user_model().objects.get(pk=pk, is_active=True)
            if h != user.get_session_auth_hash():
                raise ValueError
        except Exception:
            return erreur("Reconnectez-vous", 401)
        return vue(request, user)
    return interne


@csrf_exempt
def connexion(request):
    d = lire(request)
    user = authenticate(request, username=d.get("nom"), password=d.get("mdp"))
    return JsonResponse({"jeton": jeton(user)}) if user else erreur("Nom ou mot de passe incorrect")


@csrf_exempt
def inscription(request):
    d = lire(request)
    form = UserCreationForm({"username": d.get("nom"), "password1": d.get("mdp"), "password2": d.get("mdp")})
    if not form.is_valid():
        return erreur(" ".join(e for liste in form.errors.values() for e in liste))
    return JsonResponse({"jeton": jeton(form.save())})


@protege
def donnees(request, user):
    trajets = Trajet.objects.filter(moto__proprietaire=user)
    jour = timezone.localdate()
    total = trajets.filter(date__year=jour.year, date__month=jour.month).aggregate(s=Sum("cout"))["s"] or 0
    return JsonResponse({
        "total": float(total),
        "motos": [{"id": m.pk, "nom": str(m)} for m in Moto.objects.filter(proprietaire=user)],
        "trajets": [f"{t.date:%d/%m/%Y}  {t.moto}  {t.distance} km  {t.cout} Ar"
                    for t in trajets.order_by("-date", "-pk")[:20]],
    })


def enregistrer(form):
    if not form.is_valid():
        return erreur("Vérifiez les champs")
    form.save()
    return JsonResponse({"ok": True})


def nombres(d):
    return {k: str(v).replace(",", ".") for k, v in d.items()}


@protege
def moto(request, user):
    form = MotoForm(nombres(lire(request)))
    form.instance.proprietaire = user
    return enregistrer(form)


@protege
def trajet(request, user):
    return enregistrer(TrajetForm(user, nombres(lire(request))))
