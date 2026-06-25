from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import Usuario, PersonalProfile, ClienteProfile, Reserva

class PersonalRegistrationForm(forms.ModelForm):
    cedula = forms.CharField(max_length=10, required=True, label="Cédula")
    telefono = forms.CharField(max_length=10, required=True, label="Teléfono")
    email = forms.EmailField(required=True, label="Email")
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control py-3 border-0'}), 
        required=True, 
        label="Contraseña",
        help_text="Deje en blanco si no desea cambiar la contraseña al editar."
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control py-3 border-0'}), 
        required=True, 
        label="Confirmar Contraseña"
    )
    subtipo_personal = forms.ChoiceField(
        choices=PersonalProfile.SUBTIPO_PERSONAL_CHOICES, 
        required=True, 
        label="Puesto de Trabajo",
        widget=forms.Select(attrs={'class': 'form-select py-3 border-0'})
    )

    class Meta:
        model = Usuario 
        fields = ('username', 'email', 'first_name', 'last_name', 'cedula', 'telefono') 
        labels = {
            'first_name': 'Nombres',
            'last_name': 'Apellidos',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.instance and self.instance.pk:
            self.fields['password'].required = False
            self.fields['password_confirm'].required = False
            
            if hasattr(self.instance, 'personal_profile'):
                self.fields['subtipo_personal'].initial = self.instance.personal_profile.subtipo_personal

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password or password_confirm:
            if password != password_confirm:
                self.add_error('password_confirm', "Las contraseñas no coinciden.")

        email = cleaned_data.get('email')
        cedula = cleaned_data.get('cedula')
        
        if email:
            qs_email = Usuario.objects.filter(email=email)
            if self.instance and self.instance.pk:
                qs_email = qs_email.exclude(pk=self.instance.pk)
            if qs_email.exists():
                self.add_error('email', "Ya existe un usuario con este correo electrónico.")
        if cedula:
            qs_cedula = Usuario.objects.filter(cedula=cedula)
            if self.instance and self.instance.pk:
                qs_cedula = qs_cedula.exclude(pk=self.instance.pk)
            if qs_cedula.exists():
                self.add_error('cedula', "Ya existe un usuario con esta cédula.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email')
        user.cedula = self.cleaned_data.get('cedula')
        user.telefono = self.cleaned_data.get('telefono')
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        if self.cleaned_data.get('password'):
            user.set_password(self.cleaned_data['password'])
        
        user.tipo_usuario = 'PERSONAL_LOCAL'
        user.is_staff = True 

        if commit:
            user.save()
            personal_profile, created = PersonalProfile.objects.get_or_create(usuario=user)
            personal_profile.subtipo_personal = self.cleaned_data.get('subtipo_personal')
            personal_profile.save()

        return user


class RegistroClienteForm(UserCreationForm):
    cedula = forms.CharField(label="Cédula", max_length=10, required=True)
    first_name = forms.CharField(label="Nombres", required=True)
    last_name = forms.CharField(label="Apellidos", required=True)
    telefono = forms.CharField(label="Teléfono", max_length=10, required=True)
    email = forms.EmailField(label="Correo Electrónico", required=True)
    provincia = forms.CharField(label="Provincia", max_length=50, required=True)
    ciudad = forms.CharField(label="Ciudad/Cantón", max_length=50, required=True)
    direccion = forms.CharField(label="Dirección Exacta", max_length=200, required=True)

    class Meta(UserCreationForm.Meta):
        model = Usuario  
        fields = ['username', 'first_name', 'last_name', 'email']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if Usuario.objects.filter(email=email).exists():
            raise ValidationError("Este correo electrónico ya está registrado.")
        return email

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if Usuario.objects.filter(cedula=cedula).exists():
            raise ValidationError("Esta cédula ya se encuentra registrada.")
        return cedula

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email')
        user.cedula = self.cleaned_data.get('cedula')
        user.telefono = self.cleaned_data.get('telefono')
        user.first_name = self.cleaned_data.get('first_name')
        user.last_name = self.cleaned_data.get('last_name')
        user.tipo_usuario = 'CLIENTE'
        
        if commit:
            user.save()
            ClienteProfile.objects.create(
                usuario=user,
                provincia=self.cleaned_data.get('provincia'),
                ciudad=self.cleaned_data.get('ciudad'),
                direccion=self.cleaned_data.get('direccion')
            )
        return user
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime, time
from .models import Reserva

class ConfirmarReservaForm(forms.ModelForm):
    hora_evento_RES = forms.TimeField(
        label="Hora de inicio del evento",
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control py-3 text-dark bg-white border-primary',
            'style': 'border-width: 1px;',
        })
    )

    class Meta:
        model = Reserva
        fields = ['fecha_evento_RES', 'comprobante_pago']
        labels = {
            'fecha_evento_RES': 'Fecha de tu evento',
            'comprobante_pago': 'Comprobante de Pago (Depósito o Transferencia)',
        }
        widgets = {
            'fecha_evento_RES': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control py-3 text-dark bg-white border-primary',
                'style': 'border-width: 1px;',
            }),
            'comprobante_pago': forms.FileInput(attrs={
                'class': 'form-control py-3 text-dark bg-white border-primary',
                'style': 'border-width: 1px;',
                'accept': 'image/*'
            })
        }

    def clean(self):
        cleaned_data = super().clean()
        fecha_seleccionada = cleaned_data.get('fecha_evento_RES')
        hora_seleccionada = cleaned_data.get('hora_evento_RES')

        if fecha_seleccionada and hora_seleccionada:
            ahora = timezone.localtime(timezone.now())
            
            fecha_hora_evento = datetime.combine(fecha_seleccionada, hora_seleccionada)
            fecha_hora_evento = timezone.make_aware(fecha_hora_evento, timezone.get_current_timezone())

            if fecha_hora_evento < ahora:
                raise ValidationError({"fecha_evento_RES": "❌ La fecha y hora seleccionadas ya han pasado."})

            diferencia_tiempo = fecha_hora_evento - ahora
            horas_de_diferencia = diferencia_tiempo.total_seconds() / 3600

            if horas_de_diferencia < 4:
                raise ValidationError({
                    "hora_evento_RES": f"⚠️ Logística requiere mínimo 4 horas de anticipación para preparar bodega y transporte. Para la hora elegida, debiste agendar antes de las {(fecha_hora_evento - timezone.timedelta(hours=4)).strftime('%I:%M %p')}."
                })
            if hora_seleccionada > time(20, 0):
                raise ValidationError({"hora_evento_RES": "⚠️ Nuestro equipo operativo realiza entregas únicamente hasta las 20:00 PM."})

        return cleaned_data