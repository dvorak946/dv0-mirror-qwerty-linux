# dv0 Mirror QWERTY 0.1.3 — experimental
Port native dari script MIRROR-QWERTY.AHK yang diberikan pengguna.
Terima kasih kepada Chris, sebagaimana dicantumkan dalam script asli.

Target: Linux Mint 22.2 Cinnamon (desktop lokal), layout US QWERTY.
Engine: Python 3 + python-evdev/uinput; tray: GTK 3 + Ayatana AppIndicator.
Tidak ada logging ketikan, internet, atau telemetry. Membutuhkan akses input
global melalui service root yang hanya menerima perintah kontrol terbatas.

## Perubahan 0.1.3 — audit bug
- Semua 40 mapping dibandingkan secara independen dengan tabel AHK.
- Suspend/Resume membatalkan chord dan repeat lama sampai tombol dilepas.
- Pembersihan seluruh state keyboard saat detach, termasuk jika release gagal.
- Shift kanan/kiri + Caps Lock mengirim toggle native satu kali. Ctrl/Alt/Super
  + Caps Lock diteruskan native apabila Space tidak ditahan, sesuai hotkey
  CapsLock non-wildcard AHK.
- Space + Caps Lock mengirim Enter tanpa modifier, sesuai Send {Enter} AHK.
  Modifier fisik dilepas secara temporer dan dipulihkan. Perilaku menu desktop
  ketika Alt/Super dilepas secara sintetis belum diuji di Cinnamon.
- Target mirror yang sudah ditekan di keyboard lain tidak dilepas oleh tap
  sintetis. Repeat dikirim ke perangkat yang memegang target.
- Mengabaikan output virtual remapper lain (BUS_VIRTUAL), dan membuang
  event yang sudah mengantre sebelum grab. Jika forwarding gagal, engine
  berhenti seluruhnya agar state keyboard tidak inkonsisten.
- Quit tetap menutup tray meski daemon tidak dapat dijangkau.

Hasil: 51 pengujian otomatis, termasuk 10.240 kombinasi mapping/modifier
dan 20.000 langkah event acak. Lihat AUDIT.md untuk rincian dan checklist.
Fungsi pada hardware fisik masih membutuhkan uji.

## Perubahan 0.1.2
- Left Shift + Caps Lock sekarang mengaktifkan/menonaktifkan Caps Lock OS.
- Satu toggle per press; pengulangan otomatis Caps Lock diabaikan untuk chord.
- Caps Lock sendiri tetap Backspace; Space + Caps Lock tetap Enter.
- Jika Space dan Left Shift ditahan bersamaan, Space + Caps Lock tetap Enter.
- Right Shift + Caps Lock tidak diubah.
- Status LED Caps Lock fisik belum diteruskan; cek huruf kapital di editor.
- Uji dengan keymap US XKB aktual: q -> Q -> q setelah dua kali toggle.

## Perubahan 0.1.1
- Memperbaiki deteksi keyboard gabungan EV_KEY + EV_REL + EV_ABS, khususnya
  Logitech Wireless Keyboard PID:4023 via USB receiver.
- Mempertahankan kemampuan axes dan input properties saat membuat virtual
  keyboard; relai event REL, ABS, SW dan SYN tanpa remapping.
- Mouse/touchpad terpisah dan virtual keyboard sendiri tetap dikecualikan.
- Log hanya memuat metadata attach/detach serta kegagalan setup, bukan ketikan.
- Logika remapping asli tetap sama.

## Upgrade dari 0.1.0 / 0.1.1 / 0.1.2
Quit aplikasi dari tray terlebih dahulu, lalu install paket 0.1.3 dari folder download:
    sudo apt install ./dv0-mirror-qwerty_0.1.3_all.deb
Buka Mirror QWERTY dari menu Cinnamon. Dengan keyboard laptop dan Logitech
terhubung, status yang diharapkan Active (2). Tidak perlu reboot.
Uji Space+Q pada kedua keyboard, mouse, scroll dan touchpad.
Cabut dan pasang kembali receiver; jumlah keyboard seharusnya menyesuaikan.
Jika masih Active (1), kirim output:
    sudo journalctl -u dv0-mirror-qwerty.service -n 30 --no-pager

## Instalasi pertama
Simpan file deb, buka terminal di folder tersebut:
    sudo apt install ./dv0-mirror-qwerty_0.1.3_all.deb

Alternatif: buka paket dengan GDebi jika tersedia.
Package menyalakan service dalam kondisi IDLE, bukan remapping.
Cari Mirror QWERTY di menu Cinnamon. Membuka tray mengaktifkan remapping.
Start on login sengaja tidak aktif secara default hingga keyboard diuji.
Untuk pemeriksaan awal, siapkan mouse/touchpad yang dapat digunakan.

## Penggunaan
- Tap Space menghasilkan spasi setelah dilepas.
- Tahan Space + huruf/angka/tanda baca yang dipetakan untuk mirror.
- Caps Lock = Backspace; Space + Caps Lock = Enter.
- Left/Right Shift + Caps Lock = toggle Caps Lock OS.
- Ctrl+Space = Suspend/Resume.
- Menu tray: Suspend/Resume, Stop, Start on login, Help, Quit.
- Stop melepaskan seluruh grab keyboard; tray dan daemon idle tetap berjalan.
- Quit melepaskan keyboard dan menutup tray; daemon tetap idle.
- Start on login menyalakan aplikasi saat login berikutnya.
- Kedua Shift (kiri dan kanan) + Esc = emergency stop. Ini hanya bekerja saat
  keyboard sudah digrab oleh engine; setelah stop gunakan tray untuk Start.
- Jika tray crash/tidak mengirim heartbeat, engine berhenti dalam sekitar
  12–15 detik, selama daemon dan logind responsif.
- Jika daemon crash, kernel menutup grab; daemon restart dalam mode idle.
- Jika sesi desktop kehilangan status aktif atau logout, engine berhenti.

## Uji manual yang disarankan (misalnya di text editor)
1. Ketik qwerty biasa, tap Space di antara kata-kata.
2. Tahan Space + q,w,e,r,t; hasil poiuy tanpa spasi tambahan.
3. Tahan Space + a,s,d,f,g; hasil ;lkjh.
4. Cek Caps Lock = Backspace; Space + Caps Lock = Enter.
   Cek Left Shift + Caps Lock: ketik q -> Q, ulangi toggle -> q.
5. Tahan Shift + Space + q; hasil P.
6. Tahan/mirror satu tombol, uji repeat lalu lepaskan dalam berbagai urutan.
7. Ctrl+Space, pastikan Caps Lock, Space dan huruf kembali normal;
   ulangi untuk mengaktifkan.
8. Uji kedua Shift + Esc, pastikan tray menunjukkan Stopped.
9. Klik Start, lalu Stop dan Quit. Coba keyboard USB/Bluetooth jika ada.
10. Setelah semua lulus, boleh aktifkan Start on login.

## Pemulihan
Jika ada masalah, tekan kedua tombol Shift + Esc.
Jika masih bermasalah, gunakan terminal atau TTY yang tersedia:
    sudo systemctl stop dv0-mirror-qwerty.service
Untuk menghidupkan kembali service tanpa mengaktifkan remapping:
    sudo systemctl start dv0-mirror-qwerty.service
Lalu klik Start pada tray / buka ulang aplikasi.
Diagnosis (tidak berisi log ketikan):
    systemctl status dv0-mirror-qwerty.service --no-pager
    journalctl -u dv0-mirror-qwerty.service -n 30 --no-pager

## Menghapus
Matikan Start on login dan Quit. Lalu:
    sudo apt remove dv0-mirror-qwerty
Jika perlu hapus autostart personal yang tersisa:
    rm -f ~/.config/autostart/dv0-mirror-qwerty.desktop

## Batasan rilis pertama
51 pengujian otomatis lulus (termasuk uji keymap US XKB) di lingkungan build Debian, bukan pada
keyboard fisik Linux Mint. Paket dan sintaks diverifikasi, namun perangkat
uinput/evdev dan sesi Cinnamon tidak tersedia untuk tes integrasi.
Tombol berdasarkan posisi fisik US QWERTY; layout non-US tidak diuji.
Timing OS, pengulangan keyboard dan kombinasi modifier tertentu bisa berbeda
dari AHK. Keyboard gabungan yang memiliki tombol Q/A/Z/Space/Enter sekarang dapat
digrab dan event relatif/absolutnya diteruskan. Mouse dan touchpad terpisah
yang bukan keyboard tetap tidak di-grab. LED hardware, tombol multimedia
dan klasifikasi pointer virtual oleh desktop belum diverifikasi. Suspend masih memakai grab untuk menerima Ctrl+Space.
Jika ada remapper lain (misalnya keyd) yang sudah memegang keyboard, hentikan
dahulu agar tidak terjadi konflik. Ikon tray memerlukan dukungan AppIndicator
pada Cinnamon. Service tidak dapat dimulai dari sesi remote/non-grafis.
