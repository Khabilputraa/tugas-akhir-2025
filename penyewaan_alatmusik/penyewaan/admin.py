from django.contrib import admin
from .models import AlatMusik, Sewa

class SewaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nama', 'no_ktp', 'nama_ktp', 'alamat_ktp', 'tanggal_awal', 'tanggal_akhir', 'status_pembayaran')
    search_fields = ('nama', 'no_ktp', 'nama_ktp')  # Menambahkan pencarian berdasarkan nama dan KTP
    list_filter = ('status_pembayaran',)  # Menambahkan filter berdasarkan status pembayaran

admin.site.register(AlatMusik)
admin.site.register(Sewa)
