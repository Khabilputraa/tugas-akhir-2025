from django.db import models
from django.contrib.auth.models import User

class AlatMusik(models.Model):
    nama = models.CharField(max_length=100)
    harga = models.IntegerField()  # Ganti jadi IntegerField supaya mudah perhitungan
    deskripsi = models.TextField(default='')
    gambar = models.ImageField(upload_to='images/', blank=True, null=True)

    def __str__(self):
        return self.nama

class Sewa(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)  # Relasi user
    alat = models.ForeignKey(AlatMusik, on_delete=models.CASCADE)
    nama = models.CharField(max_length=100)
    tanggal_awal = models.DateField()
    tanggal_akhir = models.DateField()
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    status_pembayaran = models.CharField(max_length=50, default='Sudah Dibayar')
    metode_pembayaran = models.CharField(
        max_length=50,
        choices=[
            ('Cash', 'Cash'),
            ('Transfer', 'Transfer'),
            ('QRIS', 'QRIS'),
            ('Debit', 'Debit'),
        ],
        blank=True,
        null=True
    )
    no_ktp = models.CharField(max_length=20, blank=True, null=True)
    nama_ktp = models.CharField(max_length=100, blank=True, null=True)
    alamat_ktp = models.TextField(blank=True, null=True)
    jaminan_ktp = models.ImageField(upload_to='ktp/', blank=True, null=True)

class UserKTP(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='ktp')
    no_ktp = models.CharField(max_length=20, unique=True)
    nama_ktp = models.CharField(max_length=100)
    alamat_ktp = models.TextField()
    foto_ktp = models.ImageField(upload_to='foto_ktp/', null=True, blank=True)  # ini tambahan

    def __str__(self):
        return f"KTP {self.nama_ktp} ({self.no_ktp})"