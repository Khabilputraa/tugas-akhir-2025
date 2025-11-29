from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Sewa, AlatMusik
from .models import UserKTP


class CustomRegisterForm(UserCreationForm):
    no_ktp = forms.CharField(max_length=20, required=True, label="Nomor KTP")  # ✅ Tambahkan ini
    nama_ktp = forms.CharField(max_length=100, required=True, label="Nama sesuai KTP")
    alamat_ktp = forms.CharField(widget=forms.Textarea, required=True, label="Alamat sesuai KTP")
    foto_ktp = forms.ImageField(required=True, label="Foto KTP")

    class Meta:
        model = User
        fields = ['username', 'password1', 'password2', 'no_ktp', 'nama_ktp', 'alamat_ktp', 'foto_ktp']

    def clean_no_ktp(self):
        no_ktp = self.cleaned_data.get('no_ktp')
        if UserKTP.objects.filter(no_ktp=no_ktp).exists():
            raise forms.ValidationError("Nomor KTP sudah terdaftar.")
        return no_ktp


class SewaForm(forms.ModelForm):
    class Meta:
        model = Sewa
        fields = ['nama', 'no_ktp', 'alat', 'tanggal_awal', 'tanggal_akhir']
        widgets = {
            'tanggal_awal': forms.DateInput(attrs={'type': 'date'}),
            'tanggal_akhir': forms.DateInput(attrs={'type': 'date'}),
            'no_ktp': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super(SewaForm, self).__init__(*args, **kwargs)
        self.fields['nama'].widget.attrs['readonly'] = True

class AlatMusikForm(forms.ModelForm):
    class Meta:
        model = AlatMusik
        fields = ['nama', 'harga', 'deskripsi', 'gambar']
        widgets = {
            'nama': forms.TextInput(attrs={'class': 'form-control'}),
            'harga': forms.NumberInput(attrs={'class': 'form-control'}),
            'deskripsi': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'gambar': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class UserKTPForm(forms.ModelForm):
    class Meta:
        model = UserKTP
        fields = ['no_ktp', 'nama_ktp', 'alamat_ktp', 'foto_ktp']


# ADMIN

class AlatMusikForm(forms.ModelForm):
    class Meta:
        model = AlatMusik
        fields = ['nama', 'harga', 'deskripsi', 'gambar']
        widgets = {
            'nama': forms.TextInput(attrs={'class': 'form-control'}),
            'harga': forms.NumberInput(attrs={'class': 'form-control'}),
            'deskripsi': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'gambar': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }