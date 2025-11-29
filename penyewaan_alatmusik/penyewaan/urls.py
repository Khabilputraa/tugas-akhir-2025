from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from . import views

urlpatterns = [
    # Public URLs
    path('', views.beranda, name='beranda'),
    path('katalog/', views.katalog, name='katalog'),
    path('detail-alat/<int:alat_id>/', views.detail_alat, name='detail_alat'),
    path('kontak/', views.kontak, name='kontak'),

    # Auth User (Biasa)
    path('login/', views.user_login, name='login'),
    path('register/', views.user_register, name='register'),
    path('logout/', views.admin_logout, name='logout'),  # atau pakai LogoutView

    #registrasu KTP
    path('registrasi_ktp/<int:alat_id>/', views.registrasi_ktp, name='registrasi_ktp'),
    path('sewa/<int:alat_id>/', views.sewa_alat, name='sewa_alat'),
    path('halaman_sewa', views.halaman_sewa, name='halaman_sewa'),


    # Pembayaran
    path('pembayaran/<int:sewa_id>/', views.pembayaran, name='pembayaran'),

    # Download PDF
    path('sewa/<int:sewa_id>/download-pdf/', views.download_pdf_sewa, name='download_pdf_sewa'),

    # Admin Authentication URLs
    path('manage/login/', views.admin_login, name='admin_login'),
    path('manage/logout/', views.admin_logout, name='admin_logout'),

    # Custom Admin URLs
    path('manage/alat/', views.admin_alat, name='admin_alat'),
    path('manage/alat/tambah/', views.tambah_alat, name='tambah_alat'),
    path('manage/alat/edit/<int:alat_id>/', views.edit_alat, name='edit_alat'),
    path('manage/alat/hapus/<int:alat_id>/', views.hapus_alat, name='hapus_alat'),

    # Kelola Jaminan
    path('manage/jaminan/', views.kelola_jaminan, name='kelola_jaminan'),

]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)