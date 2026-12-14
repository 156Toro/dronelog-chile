from django import forms

from .models import Operacion


class DatosOperacionForm(forms.ModelForm):
    """HU-15: solo los datos que el archivo DJI no registra. Los datos del vuelo no se editan."""

    class Meta:
        model = Operacion
        fields = ["mision", "lugar", "observaciones"]
        labels = {"mision": "Misión", "lugar": "Lugar", "observaciones": "Observaciones"}
        widgets = {
            "mision": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej.: Ronda perimetral nocturna"}),
            "lugar": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej.: Faena Los Bronces, sector norte"}),
            "observaciones": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }
