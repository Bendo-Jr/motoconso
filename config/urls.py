from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from suivi import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("connexion/", auth.LoginView.as_view(), name="login"),
    path("deconnexion/", auth.LogoutView.as_view(), name="logout"),
    path("inscription/", views.inscription, name="inscription"),
    path("", views.accueil, name="accueil"),
    path("moto/", views.ajouter_moto, name="moto"),
    path("trajet/", views.ajouter_trajet, name="trajet"),
    path("trajet/<int:pk>/supprimer/", views.supprimer, name="supprimer"),
]

urlpatterns += [
    path("moto/<int:pk>/modifier/", views.modifier_moto, name="modifier_moto"),
    path("moto/<int:pk>/supprimer/", views.supprimer_moto, name="supprimer_moto"),
]

urlpatterns += [
    path("pleins/", views.pleins, name="pleins"),
    path("pleins/<int:pk>/supprimer/", views.supprimer_plein, name="supprimer_plein"),
]

urlpatterns += [path("langue/<str:code>/", views.langue, name="langue")]

from suivi import api
urlpatterns += [path(f"api/{nom}/", getattr(api, nom)) for nom in
                ("connexion", "inscription", "donnees", "moto", "trajet")]
