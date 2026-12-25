from django import forms
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Moto, Trajet


class MotoForm(forms.ModelForm):
    class Meta:
        model = Moto
        fields = ["marque", "modele", "consommation"]


class TrajetForm(forms.ModelForm):
    class Meta:
        model = Trajet
        fields = ["moto", "date", "distance", "prix_litre"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["moto"].queryset = Moto.objects.filter(proprietaire=user)


def formulaire(request, form, titre, bouton):
    return render(request, "formulaire.html", {"form": form, "titre": titre, "bouton": bouton})


def inscription(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("moto")
    return formulaire(request, form, "Créer un compte", "Créer mon compte")


@login_required
def accueil(request):
    trajets = Trajet.objects.filter(moto__proprietaire=request.user)
    jour = timezone.localdate()
    mois = trajets.filter(date__year=jour.year, date__month=jour.month).aggregate(
        cout=Sum("cout"), litres=Sum("litres"), km=Sum("distance"))
    return render(request, "accueil.html", {
        "mois": mois,
        "graphe": six_mois(trajets),
        "trajets": trajets.select_related("moto").order_by("-date", "-pk")[:30],
        "motos": Moto.objects.filter(proprietaire=request.user),
    })


@login_required
def ajouter_moto(request):
    form = MotoForm(request.POST or None)
    if form.is_valid():
        form.instance.proprietaire = request.user
        form.save()
        return redirect("accueil")
    return formulaire(request, form, "Ajouter ma moto", "Enregistrer la moto")


@login_required
def ajouter_trajet(request):
    if not Moto.objects.filter(proprietaire=request.user).exists():
        return redirect("moto")
    form = TrajetForm(request.user, request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("accueil")
    return formulaire(request, form, "Nouveau trajet", "Calculer et enregistrer")


@login_required
@require_POST
def supprimer(request, pk):
    get_object_or_404(Trajet, pk=pk, moto__proprietaire=request.user).delete()
    return redirect("accueil")


@login_required
def modifier_moto(request, pk):
    moto = get_object_or_404(Moto, pk=pk, proprietaire=request.user)
    form = MotoForm(request.POST or None, instance=moto)
    if form.is_valid():
        form.save()
        return redirect("accueil")
    return formulaire(request, form, "Modifier ma moto", "Enregistrer")


@login_required
def supprimer_moto(request, pk):
    moto = get_object_or_404(Moto, pk=pk, proprietaire=request.user)
    if request.method == "POST":
        moto.delete()
        return redirect("accueil")
    return render(request, "confirmer.html", {"moto": moto})


def six_mois(trajets):
    jour = timezone.localdate()
    barres = []
    for recul in range(5, -1, -1):
        annee, mois = divmod(jour.year * 12 + jour.month - 1 - recul, 12)
        total = trajets.filter(date__year=annee, date__month=mois + 1).aggregate(s=Sum("cout"))["s"] or 0
        barres.append({"nom": f"{mois + 1:02d}/{annee}", "cout": total})
    maxi = max(b["cout"] for b in barres) or 1
    for b in barres:
        b["pct"] = int(b["cout"] * 100 / maxi)
    return barres


from .models import Plein


class PleinForm(forms.ModelForm):
    class Meta:
        model = Plein
        fields = ["moto", "date", "kilometrage", "litres", "prix_litre"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["moto"].queryset = Moto.objects.filter(proprietaire=user)


@login_required
def pleins(request):
    form = PleinForm(request.user, request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("pleins")
    bilan = []
    for moto in Moto.objects.filter(proprietaire=request.user):
        liste = list(Plein.objects.filter(moto=moto).order_by("kilometrage"))
        conso = None
        if len(liste) > 1:
            km = liste[-1].kilometrage - liste[0].kilometrage
            if km > 0:
                conso = sum(p.litres for p in liste[1:]) * 100 / km
        bilan.append({"moto": moto, "conso": conso, "pleins": liste[::-1]})
    return render(request, "pleins.html", {"form": form, "bilan": bilan})


@login_required
@require_POST
def supprimer_plein(request, pk):
    get_object_or_404(Plein, pk=pk, moto__proprietaire=request.user).delete()
    return redirect("pleins")


MotoForm.base_fields["marque"].widget.attrs.update(list="marques", placeholder="Choisir ou écrire", autocomplete="off")
MotoForm.base_fields["modele"].widget.attrs.update(list="modeles", placeholder="Choisir ou écrire", autocomplete="off")


def langue(request, code):
    reponse = redirect("accueil")
    reponse.set_cookie("lang", "mg" if code == "mg" else "fr", max_age=31536000, samesite="Lax")
    return reponse
