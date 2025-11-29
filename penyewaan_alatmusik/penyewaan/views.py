from django.shortcuts import render, get_object_or_404, redirect
from .models import AlatMusik, Sewa, UserKTP
from .forms import CustomRegisterForm  # Tambahkan Sewa di sini
from .forms import SewaForm
from datetime import timedelta
from django.utils import timezone
from django.contrib import messages
from .forms import AlatMusikForm
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import os
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.shortcuts import render
from django.urls import reverse

# Import untuk authentication
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm

# Import untuk validasi file
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from PIL import Image
import mimetypes


def user_login(request):
    if request.user.is_authenticated:
        return redirect('beranda')  # kalau sudah login, langsung ke beranda

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('beranda')
        else:
            messages.error(request, 'Username atau password salah.')
    else:
        form = AuthenticationForm()
    return render(request, 'penyewaan/login.html', {'form': form})

def user_register(request):
    if request.user.is_authenticated:
        return redirect('beranda')

    if request.method == 'POST':
        form = CustomRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            # Simpan user
            user = form.save()

            # Simpan data KTP yang terhubung ke user
            UserKTP.objects.create(
                user=user,
                nama_ktp=form.cleaned_data.get('nama_ktp'),
                alamat_ktp=form.cleaned_data.get('alamat_ktp'),
                foto_ktp=form.cleaned_data.get('foto_ktp'),
                no_ktp=form.cleaned_data.get('no_ktp'),
            )

            messages.success(request, 'Pendaftaran berhasil. Silakan login.')
            return redirect('login')
        else:
            messages.error(request, 'Terjadi kesalahan. Pastikan data valid.')
    else:
        form = CustomRegisterForm()

    return render(request, 'penyewaan/register.html', {'form': form})


def beranda(request):
    return render(request, 'penyewaan/beranda.html')

def katalog(request, alat_id=None):
    if alat_id:
        alat = get_object_or_404(AlatMusik, id=alat_id)
        # UBAH INI ⬇️  
        return render(request, 'penyewaan/katalog.html', {'alat': alat})  # Bukan detail_alat.html
    else:
        alat_list = AlatMusik.objects.all()
        return render(request, 'penyewaan/katalog.html', {'alat_list': alat_list})


def kontak(request):
    return render(request, 'penyewaan/kontak.html')

def detail_alat(request, alat_id):
    alat = get_object_or_404(AlatMusik, id=alat_id)
    return render(request, 'penyewaan/katalog.html', {'alat': alat})  # Bukan detail_alat.html

@login_required(login_url='login')
def sewa_alat(request, alat_id):
    alat = get_object_or_404(AlatMusik, id=alat_id)

    try:
        ktp = request.user.ktp
    except UserKTP.DoesNotExist:
        return redirect('registrasi_ktp', alat_id=alat_id)

    if request.method == 'POST':
        form = SewaForm(request.POST, request.FILES)
        if form.is_valid():
            sewa = form.save(commit=False)
            sewa.user = request.user

            # ❌ JANGAN menimpa sewa.alat di sini
            # sewa.alat = alat

            sewa.no_ktp = ktp.no_ktp
            sewa.nama_ktp = ktp.nama_ktp
            sewa.alamat_ktp = ktp.alamat_ktp
            sewa.jaminan_ktp = ktp.foto_ktp

            if sewa.tanggal_awal < (timezone.now().date() + timedelta(days=2)):
                messages.error(request, 'Tanggal pemesanan terlalu mepet. Minimal H-2 dari hari ini.')
                return render(request, 'penyewaan/sewa_alat.html', {
                    'form': form,
                    'alat': alat
                })

            if sewa.tanggal_awal and sewa.tanggal_akhir:
                durasi_hari = (sewa.tanggal_akhir - sewa.tanggal_awal).days
                if durasi_hari >= 0:
                    sewa.tanggal_kembali = sewa.tanggal_akhir
                    sewa.total_harga = durasi_hari * sewa.alat.harga  # ✅ gunakan alat dari form, bukan dari URL

            sewa.save()
            return redirect('pembayaran', sewa_id=sewa.id)
        else:
            messages.error(request, 'Form tidak valid. Mohon periksa kembali.')
    else:
        form = SewaForm(initial={
            'nama': ktp.nama_ktp,
            'no_ktp': ktp.no_ktp,
            'alat': alat
        })

    return render(request, 'penyewaan/sewa_alat.html', {
        'form': form,
        'alat': alat
    })

@login_required(login_url='login')
def halaman_sewa(request):
    try:
        ktp = request.user.ktp
    except UserKTP.DoesNotExist:
        return redirect('registrasi_ktp', alat_id=None)  # Alat_id tidak digunakan di sini

    if request.method == 'POST':
        form = SewaForm(request.POST, request.FILES)
        if form.is_valid():
            sewa = form.save(commit=False)
            sewa.user = request.user

            sewa.no_ktp = ktp.no_ktp
            sewa.nama_ktp = ktp.nama_ktp
            sewa.alamat_ktp = ktp.alamat_ktp
            sewa.jaminan_ktp = ktp.foto_ktp

            if sewa.tanggal_awal < (timezone.now().date() + timedelta(days=2)):
                messages.error(request, 'Tanggal pemesanan terlalu mepet. Minimal H-2 dari hari ini.')
                return render(request, 'penyewaan/halaman_sewa.html', {
                    'form': form,
                    'alat': sewa.alat  # ✅ Tambahkan ini
                })

            if sewa.tanggal_awal and sewa.tanggal_akhir:
                durasi_hari = (sewa.tanggal_akhir - sewa.tanggal_awal).days
                if durasi_hari >= 0:
                    sewa.tanggal_kembali = sewa.tanggal_akhir
                    alat_dari_form = form.cleaned_data.get('alat')  # ✅ Ambil dari form
            if alat_dari_form:
                sewa.alat = alat_dari_form  # Pastikan alat disimpan juga
                sewa.total_harga = durasi_hari * alat_dari_form.harga


            sewa.save()
            return redirect('pembayaran', sewa_id=sewa.id)
        else:
            messages.error(request, 'Form tidak valid. Mohon periksa kembali.')
    else:
        form = SewaForm(initial={
            'nama': ktp.nama_ktp,
            'no_ktp': ktp.no_ktp,
        })

    # ✅ Ambil alat dari form jika tersedia
    alat_dari_form = None
    if form.initial.get('alat'):
        alat_dari_form = form.initial.get('alat')
    elif form.data.get('alat'):
        try:
            alat_dari_form = AlatMusik.objects.get(id=form.data.get('alat'))
        except:
            alat_dari_form = None

    return render(request, 'penyewaan/halaman_sewa.html', {
        'form': form,
        'alat': alat_dari_form  # ✅ Tambahkan ke context
    })



@login_required(login_url='login')
def registrasi_ktp(request, alat_id):
    try:
        user_ktp = UserKTP.objects.get(user=request.user)
        # Kalau sudah ada data, langsung ke form sewa
        return redirect('sewa_alat', alat_id=alat_id)
    except UserKTP.DoesNotExist:
        pass  # lanjut tampilkan form

    if request.method == 'POST':
        no_ktp = request.POST.get('no_ktp')
        nama_ktp = request.POST.get('nama_ktp')
        alamat_ktp = request.POST.get('alamat_ktp')

        # Simpan/update ke model UserKTP
        user_ktp, created = UserKTP.objects.update_or_create(
            user=request.user,
            defaults={
                'no_ktp': no_ktp,
                'nama_ktp': nama_ktp,
                'alamat_ktp': alamat_ktp,
            }
        )
        return redirect('sewa_alat', alat_id=alat_id)

    return render(request, 'penyewaan/registrasi_ktp.html')


def pembayaran(request, sewa_id):
    from .models import Sewa

    sewa = get_object_or_404(Sewa, id=sewa_id)
    jumlah_hari = (sewa.tanggal_akhir - sewa.tanggal_awal).days or 1
    harga_per_hari = int(sewa.alat.harga)
    total_harga = jumlah_hari * harga_per_hari

    return render(request, 'penyewaan/pembayaran.html', {
        'sewa': sewa,
        'jumlah_hari': jumlah_hari,
        'total_harga': total_harga,
    })

def validate_file_upload(file):
    """Validasi file upload untuk KTP"""
    # Validasi ukuran file (maksimal 5MB)
    if file.size > 5 * 1024 * 1024:  # 5MB
        raise ValidationError("Ukuran file terlalu besar. Maksimal 5MB.")
    
    # Validasi tipe file
    allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf']
    file_type = mimetypes.guess_type(file.name)[0]
    
    if file_type not in allowed_types:
        raise ValidationError("Format file tidak didukung. Gunakan JPG, PNG, atau PDF.")
    
    # Validasi untuk file gambar
    if file_type.startswith('image/'):
        try:
            # Buka gambar untuk validasi
            img = Image.open(file)
            img.verify()  # Verify bahwa ini adalah gambar valid
            
            # Reset file pointer setelah verify
            file.seek(0)
            
            # Validasi dimensi minimum
            img = Image.open(file)
            width, height = img.size
            if width < 300 or height < 200:
                raise ValidationError("Resolusi gambar terlalu kecil. Minimal 300x200 pixel.")
                
        except Exception as e:
            raise ValidationError("File gambar tidak valid atau rusak.")
    
    return True

def upload_jaminan(request, sewa_id):
    """View untuk upload jaminan KTP"""
    sewa = get_object_or_404(Sewa, id=sewa_id)
    
    if request.method == 'POST':
        try:
            # Ambil data dari form
            no_ktp = request.POST.get('no_ktp', '').strip()
            nama_ktp = request.POST.get('nama_ktp', '').strip()
            alamat_ktp = request.POST.get('alamat_ktp', '').strip()
            foto_ktp = request.FILES.get('foto_ktp')
            
            # Validasi data wajib
            if not no_ktp or not nama_ktp or not alamat_ktp:
                messages.error(request, 'Semua field wajib diisi.')
                return redirect('pembayaran', sewa_id=sewa_id)
            
            # Validasi nomor KTP (16 digit)
            if not no_ktp.isdigit() or len(no_ktp) != 16:
                messages.error(request, 'Nomor KTP harus 16 digit angka.')
                return redirect('pembayaran', sewa_id=sewa_id)
            
            # Validasi file upload (wajib jika belum ada)
            if foto_ktp:
                try:
                    validate_file_upload(foto_ktp)
                except ValidationError as e:
                    messages.error(request, str(e))
                    return redirect('pembayaran', sewa_id=sewa_id)
            elif not sewa.jaminan_ktp:
                messages.error(request, 'Foto KTP wajib diupload.')
                return redirect('pembayaran', sewa_id=sewa_id)
            
            # Update data sewa
            sewa.no_ktp = no_ktp
            sewa.nama_ktp = nama_ktp
            sewa.alamat_ktp = alamat_ktp
            
            # Upload foto jika ada
            if foto_ktp:
                # Hapus file lama jika ada
                if sewa.jaminan_ktp:
                    try:
                        default_storage.delete(sewa.jaminan_ktp.name)
                    except:
                        pass  # Ignore jika file tidak ada
                
                # Simpan file baru
                sewa.jaminan_ktp = foto_ktp
            
            sewa.save()
            
            # Pesan sukses
            if foto_ktp:
                messages.success(request, 'Jaminan KTP berhasil diupload!')
            else:
                messages.success(request, 'Data jaminan berhasil diperbarui!')
            
            return redirect('pembayaran', sewa_id=sewa_id)
            
        except Exception as e:
            messages.error(request, f'Terjadi kesalahan: {str(e)}')
            return redirect('pembayaran', sewa_id=sewa_id)
    
    # Jika method bukan POST, redirect ke halaman pembayaran
    return redirect('pembayaran', sewa_id=sewa_id)

# AUTHENTICATION VIEWS
def admin_login(request):
    if request.user.is_authenticated and request.user.is_superuser:
        return redirect('admin_alat')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None and user.is_superuser:
                login(request, user)
                messages.success(request, f'Selamat datang, {username}!')
                return redirect('admin_alat')
            else:
                messages.error(request, 'Akses ditolak. Hanya admin yang dapat login.')
        else:
            messages.error(request, 'Username atau password tidak valid.')
    else:
        form = AuthenticationForm()
    
    return render(request, 'penyewaan/admin_login.html', {'form': form})

def admin_logout(request):
    logout(request)
    messages.success(request, 'Anda telah logout.')
    return redirect('beranda')

# Helper function untuk check admin
def is_admin(user):
    return user.is_authenticated and user.is_superuser

def download_pdf_sewa(request, sewa_id):
    # Ambil object sewa atau return 404 jika tidak ditemukan
    sewa = get_object_or_404(Sewa, id=sewa_id)

    # Hitung jumlah hari (minimal 1 hari)
    jumlah_hari = (sewa.tanggal_akhir - sewa.tanggal_awal).days
    if jumlah_hari <= 0:
        jumlah_hari = 1  # Minimal 1 hari
    
    # Hitung harga
    harga_per_hari = int(sewa.alat.harga)
    total_harga = jumlah_hari * harga_per_hari

    # Setup response PDF
    response = HttpResponse(content_type='application/pdf')
    # Bersihkan nama file dari karakter yang tidak diinginkan
    safe_nama = "".join(c for c in sewa.nama if c.isalnum() or c in (' ', '-', '_')).rstrip()
    response['Content-Disposition'] = f'attachment; filename="Sewa_{sewa.id}_{safe_nama}.pdf"'

    # Setup document
    doc = SimpleDocTemplate(response, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
    styles = getSampleStyleSheet()
    story = []

    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.darkblue
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=12,
        textColor=colors.darkblue
    )

    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=6,
    )

    # Title
    story.append(Paragraph("BUKTI PENYEWAAN ALAT MUSIK", title_style))
    story.append(Spacer(1, 20))

    # Detail penyewaan
    story.append(Paragraph("DETAIL PENYEWAAN", heading_style))

    # Data table
    data = [
        ['ID Sewa', f'#{sewa.id}'],
        ['Nama Penyewa', sewa.nama],
        ['Alat yang Disewa', sewa.alat.nama],
        ['Tanggal Sewa', sewa.tanggal_awal.strftime('%d/%m/%Y')],
        ['Tanggal Kembali', sewa.tanggal_akhir.strftime('%d/%m/Y')],
        ['Durasi', f'{jumlah_hari} hari'],
        ['Harga per Hari', f'Rp {harga_per_hari:,}'],
        ['Total Harga', f'Rp {total_harga:,}'],
    ]

    # Tambahkan info jaminan jika ada
    if sewa.no_ktp:
        data.append(['No. KTP Jaminan', sewa.no_ktp])
    if sewa.nama_ktp:
        data.append(['Nama KTP', sewa.nama_ktp])

    # Tambahkan info pembayaran jika ada
    if sewa.metode_pembayaran:
        data.append(['Metode Pembayaran', sewa.metode_pembayaran])
    
    if sewa.status_pembayaran:
        data.append(['Status Pembayaran', sewa.status_pembayaran])

    # Create table
    table = Table(data, colWidths=[2*inch, 3*inch])
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    story.append(table)
    story.append(Spacer(1, 30))

    # Catatan penting
    story.append(Paragraph("CATATAN PENTING:", heading_style))
    catatan = [
        "• Harap membawa alat musik dalam kondisi baik saat pengembalian",
        "• Keterlambatan pengembalian akan dikenakan denda sesuai ketentuan",
        "• Kerusakan alat menjadi tanggung jawab penyewa",
        "• KTP akan dikembalikan setelah alat dikembalikan",
        "• Simpan bukti ini sebagai tanda bukti penyewaan"
    ]

    for note in catatan:
        story.append(Paragraph(note, normal_style))

    story.append(Spacer(1, 40))

    # Footer
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=10,
        alignment=TA_CENTER,
        textColor=colors.grey
    )

    story.append(Paragraph(f"Dokumen ini digenerate pada {timezone.now().strftime('%d/%m/%Y %H:%M:%S')}", footer_style))
    story.append(Paragraph("Terima kasih telah mempercayai layanan kami!", footer_style))

    # Build PDF
    try:
        doc.build(story)
        return response
    except Exception as e:
        # Jika terjadi error saat generate PDF
        return HttpResponse(f"Error generating PDF: {str(e)}", status=500)

# VIEW ADMIN (dengan login required)
@user_passes_test(is_admin, login_url='admin_login')
def admin_alat(request):
    """View untuk mengelola alat musik dan melihat data sewa"""
    alat_list = AlatMusik.objects.all()
    # Jika ingin menampilkan tombol kelola jaminan, ambil juga data sewa
    sewa_list = Sewa.objects.all().select_related('alat', 'user').order_by('-id')
    
    return render(request, 'penyewaan/admin_alat.html', {
        'alat_list': alat_list,
        'sewa_list': sewa_list,  # Tambahkan ini
    })

@user_passes_test(is_admin, login_url='admin_login')
def admin_sewa(request):
    """View untuk mengelola data sewa dan jaminan"""
    sewa_list = Sewa.objects.all().order_by('-id')
    return render(request, 'penyewaan/admin_sewa.html', {'sewa_list': sewa_list})

@user_passes_test(is_admin, login_url='admin_login')
def detail_sewa_admin(request, sewa_id):
    """View untuk melihat detail sewa dan jaminan"""
    sewa = get_object_or_404(Sewa, id=sewa_id)
    
    # Hitung jumlah hari sewa
    jumlah_hari = (sewa.tanggal_akhir - sewa.tanggal_awal).days or 1
    harga_per_hari = int(sewa.alat.harga)
    total_harga = jumlah_hari * harga_per_hari
    
    return render(request, 'penyewaan/detail_sewa_admin.html', {
        'sewa': sewa,
        'jumlah_hari': jumlah_hari,
        'total_harga': total_harga,
    })

@user_passes_test(is_admin, login_url='admin_login')
def tambah_alat(request):
    if request.method == 'POST':
        form = AlatMusikForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Alat musik berhasil ditambahkan.')
            return redirect('admin_alat')
    else:
        form = AlatMusikForm()
    return render(request, 'penyewaan/form_alat.html', {'form': form, 'judul': 'Tambah Alat Musik'})

@user_passes_test(is_admin, login_url='admin_login')
def edit_alat(request, alat_id):
    alat = get_object_or_404(AlatMusik, id=alat_id)
    if request.method == 'POST':
        form = AlatMusikForm(request.POST, request.FILES, instance=alat)
        if form.is_valid():
            form.save()
            messages.success(request, 'Data alat musik berhasil diperbarui.')
            return redirect('admin_alat')
    else:
        form = AlatMusikForm(instance=alat)
    return render(request, 'penyewaan/form_alat.html', {'form': form, 'judul': 'Edit Alat Musik'})

@user_passes_test(is_admin, login_url='admin_login')
def hapus_alat(request, alat_id):
    alat = get_object_or_404(AlatMusik, id=alat_id)
    if request.method == 'POST':
        alat.delete()
        messages.success(request, 'Alat musik berhasil dihapus.')
        return redirect('admin_alat')
    return render(request, 'penyewaan/konfirmasi_hapus.html', {'alat': alat})


@user_passes_test(is_admin, login_url='admin_login')
def lihat_ktp(request, sewa_id):
    """View untuk melihat bukti KTP jaminan"""
    sewa = get_object_or_404(Sewa, id=sewa_id)
    
    # Pastikan jaminan KTP ada
    if not sewa.jaminan_ktp:
        messages.error(request, 'Jaminan KTP tidak ditemukan untuk sewa ini.')
        return redirect('detail_sewa_admin', sewa_id=sewa_id)
    
    # Hitung jumlah hari dan total harga
    jumlah_hari = (sewa.tanggal_akhir - sewa.tanggal_awal).days or 1
    harga_per_hari = int(sewa.alat.harga)
    total_harga = jumlah_hari * harga_per_hari
    
    # Cek apakah file KTP adalah PDF atau gambar
    file_extension = sewa.jaminan_ktp.name.lower().split('.')[-1]
    is_pdf = file_extension == 'pdf'
    is_image = file_extension in ['jpg', 'jpeg', 'png']
    
    return render(request, 'penyewaan/lihat_ktp.html', {
        'sewa': sewa,
        'jumlah_hari': jumlah_hari,
        'total_harga': total_harga,
        'is_pdf': is_pdf,
        'is_image': is_image,
    })

@user_passes_test(is_admin, login_url='admin_login')
def download_ktp(request, sewa_id):
    """View untuk download file KTP"""
    sewa = get_object_or_404(Sewa, id=sewa_id)
    
    if not sewa.jaminan_ktp:
        messages.error(request, 'File KTP tidak ditemukan.')
        return redirect('detail_sewa_admin', sewa_id=sewa_id)
    
    try:
        # Ambil file dari storage
        file_path = sewa.jaminan_ktp.path
        
        # Setup response
        response = HttpResponse(content_type='application/octet-stream')
        
        # Buat nama file yang aman
        safe_nama = "".join(c for c in sewa.nama if c.isalnum() or c in (' ', '-', '_')).rstrip()
        file_extension = sewa.jaminan_ktp.name.split('.')[-1]
        filename = f"KTP_{sewa.id}_{safe_nama}.{file_extension}"
        
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        # Baca dan kirim file
        with open(file_path, 'rb') as f:
            response.write(f.read())
        
        return response
        
    except Exception as e:
        messages.error(request, f'Gagal mendownload file: {str(e)}')
        return redirect('detail_sewa_admin', sewa_id=sewa_id)

from django.db.models import Q

def is_admin(user):
    return user.is_staff or user.is_superuser

@login_required
def kelola_jaminan(request):
    query = request.GET.get('q', '')  # optional filter

    sewa_list = Sewa.objects.filter(user=request.user).order_by('-tanggal_awal')

    if query:
        sewa_list = sewa_list.filter(
            Q(nama__icontains=query) |
            Q(alat__nama__icontains=query) |
            Q(id__icontains=query)
        )

    context = {
        'title': 'Kelola Jaminan User',
        'sewa_list': sewa_list,
    }
    return render(request, 'penyewaan/kelola_jaminan.html', context)