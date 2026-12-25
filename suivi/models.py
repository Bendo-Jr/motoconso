from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

POSITIF = [MinValueValidator(Decimal("0.01"))]


class Moto(models.Model):
    proprietaire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    marque = models.CharField("Marque", max_length=40)
    modele = models.CharField("Modèle", max_length=40, blank=True)
    consommation = models.DecimalField("Litres aux 100 km", max_digits=5,
                                       decimal_places=2, validators=POSITIF)

    def __str__(self):
        return f"{self.marque} {self.modele}".strip()


class Trajet(models.Model):
    moto = models.ForeignKey(Moto, on_delete=models.CASCADE)
    date = models.DateField("Date", default=timezone.localdate)
    distance = models.DecimalField("Distance (km)", max_digits=7,
                                   decimal_places=1, validators=POSITIF)
    prix_litre = models.DecimalField("Prix d'un litre (Ar)", max_digits=8,
                                     decimal_places=0, validators=POSITIF)
    litres = models.DecimalField(max_digits=9, decimal_places=2, editable=False)
    cout = models.DecimalField(max_digits=12, decimal_places=0, editable=False)

    def save(self, *args, **kwargs):
        litres = self.distance * self.moto.consommation / 100
        self.litres = litres.quantize(Decimal("0.01"))
        self.cout = (litres * self.prix_litre).quantize(Decimal("1"))
        super().save(*args, **kwargs)


class Plein(models.Model):
    moto = models.ForeignKey(Moto, on_delete=models.CASCADE)
    date = models.DateField("Date", default=timezone.localdate)
    kilometrage = models.PositiveIntegerField("Compteur (km)")
    litres = models.DecimalField("Litres ajoutés", max_digits=6, decimal_places=2, validators=POSITIF)
    prix_litre = models.DecimalField("Prix d'un litre (Ar)", max_digits=8, decimal_places=0, validators=POSITIF)
