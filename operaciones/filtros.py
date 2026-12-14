"""Filtro de operaciones por fecha, piloto y aeronave (HU-17).

Lo usan el listado (HU-12), el panel (HU-16) y las exportaciones (HU-19, HU-20), de modo que
lo que el usuario ve en pantalla es exactamente lo que descarga.
"""
from django import forms

from cuentas.models import Rol
from flota.models import Aeronave, Piloto

from .models import Operacion


class FiltroOperacionesForm(forms.Form):
    desde = forms.DateField(required=False, label="Desde", widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, label="Hasta", widget=forms.DateInput(attrs={"type": "date"}))
    piloto = forms.ModelChoiceField(queryset=Piloto.objects.none(), required=False, empty_label="Todos los pilotos")
    aeronave = forms.ModelChoiceField(queryset=Aeronave.objects.none(), required=False,
                                      empty_label="Todas las aeronaves")

    def __init__(self, *args, empresa=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["piloto"].queryset = Piloto.objects.filter(empresa=empresa)
        self.fields["aeronave"].queryset = Aeronave.objects.filter(empresa=empresa)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "form-select form-select-sm" if isinstance(
                campo, forms.ModelChoiceField) else "form-control form-control-sm")

    def clean(self):
        datos = super().clean()
        if datos.get("desde") and datos.get("hasta") and datos["desde"] > datos["hasta"]:
            raise forms.ValidationError("La fecha «Desde» no puede ser posterior a «Hasta».")
        return datos


def operaciones_visibles(usuario):
    """Operaciones que el usuario puede consultar: las de su empresa; el piloto, solo las propias."""
    qs = (Operacion.objects.filter(empresa=usuario.empresa)
          .select_related("piloto", "aeronave", "bateria", "registro"))
    if usuario.tiene_rol(Rol.PILOTO):
        qs = qs.filter(registro__enviado_por=usuario) | qs.filter(piloto__usuario=usuario)
    return qs.distinct()


def filtrar(usuario, datos_get):
    """Devuelve (formulario, queryset filtrado). Si el formulario no es válido, no aplica filtros."""
    form = FiltroOperacionesForm(datos_get or None, empresa=usuario.empresa)
    qs = operaciones_visibles(usuario)
    if form.is_bound and form.is_valid():
        d = form.cleaned_data
        if d.get("desde"):
            qs = qs.filter(inicio__date__gte=d["desde"])
        if d.get("hasta"):
            qs = qs.filter(inicio__date__lte=d["hasta"])
        if d.get("piloto"):
            qs = qs.filter(piloto=d["piloto"])
        if d.get("aeronave"):
            qs = qs.filter(aeronave=d["aeronave"])
    return form, qs.order_by("-inicio")
