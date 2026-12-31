# Mirror QWERTY 0.1.3 — audit
Baseline: source 0.1.2 dan MIRROR-QWERTY.AHK milik pengguna.
Tujuan: deteksi regresi dan perbedaan perilaku yang bisa diuji dari kode.

## Temuan dan perbaikan
| Temuan pada 0.1.2 | Dampak | Perbaikan 0.1.3 |
|---|---|---|
| Repeat chord lama setelah suspend | Huruf masih di-mirror pada mode normal | Batalkan rute chord/repeat lama sampai dilepas |
| Space lama tertahan selama suspend/resume | Layer mirror aktif tanpa press baru | Hapus state space pada perubahan mode |
| Release virtual keyboard gagal saat detach | Rute Shift/Space dapat tertinggal | Bersihkan rute sebelum mengirim release; coba seluruh release |
| Right Shift / Ctrl / Alt / Super + Caps Lock | Bisa memicu Backspace (bahkan Ctrl+Backspace) | Native Caps Lock jika modifier ditekan tanpa Space |
| Modifier tetap aktif untuk Space + Caps Lock | Shift+Enter / Ctrl+Enter, bukan Enter biasa | Lepas modifier sementara dan restore (uji desktop diperlukan) |
| Target mirror sedang ditahan di keyboard lain | Key release sintetik bisa mengganggu keyboard lain | Repeat pada virtual device yang sudah memegang target |
| Event mengantre sejak device dibuka, sebelum grab | Potensi ketikan ganda selama attach | Drain queue dan recheck active keys sebelum grab |
| Output remapper virtual pihak lain dapat masuk kembali | Konflik/feedback loop | Tolak BUS_VIRTUAL |
| Error write pada output antar-keyboard | State mungkin inkonsisten | Stop semua grab pada kegagalan forwarding |
| Quit menolak keluar jika daemon tidak merespons | Tray tidak bisa ditutup | Beri informasi pemulihan dan tutup tray |

Tiga regresi pertama direproduksi langsung menggunakan engine 0.1.2.
Temuan modifier berasal dari perbandingan kode dengan AHK v1: hotkey
non-wildcard hanya match modifier yang didefinisikan; kombinasi custom
berperilaku wildcard. Send {Enter} normal tidak mempertahankan modifier
secara implisit. Referensi:
- https://github.com/AutoHotkey/AutoHotkeyDocs/blob/v1/docs/Hotkeys.htm
- https://github.com/AutoHotkey/AutoHotkeyDocs/blob/v1/docs/lib/Send.htm

## Hasil pengujian otomatis
51 test lulus di lingkungan build. Cakupan:
- Pemetaan lengkap 40 tombol, dibandingkan dengan tabel asli independen.
- 40 mapping x 256 subset modifier fisik = 10.240 skenario output.
- 100 seed x 200 langkah event acak = 20.000 langkah.
- Uji XKB US aktual: Caps Lock q -> Q -> q.
- Mode switch, repeat, release, cabut keyboard, collision multi-device.
- Service: start/suspend/resume/stop, akses user, heartbeat, fake attach/detach,
  failure cleanup, penolakan perangkat virtual. Ini simulasi, bukan uji kernel.
- Uji pemilihan keyboard, passthrough REL/ABS/SW, SYN_DROPPED.
- Build/ekstraksi paket DEB, kompilasi sintaks Python, shell syntax.

## Pengujian manual pada Linux Mint
Lakukan di editor kosong. Jangan aktifkan autostart sampai hasil stabil.
[ ] Keyboard laptop: seluruh baris mirror, tanpa spasi tambahan.
[ ] Logitech: seluruh baris mirror, mouse/scroll/touchpad tidak terganggu.
[ ] Tahan Space lalu 12345 = 09876; qwert = poiuy; asdfg = ;lkjh;
    zxcvb = /.,mn. Uji arah balik juga.
[ ] Shift+Space+q = P, Shift+Space+1 = ), Shift+Space+a = :,
    Shift+Space+z = ? pada US QWERTY.
[ ] Kedua Shift dapat digunakan; Left/Right Shift+Caps Lock toggle kapital.
[ ] Caps Lock biasa = Backspace; Space+Caps Lock = Enter.
[ ] Space+Shift+Caps Lock = Enter tanpa Shift.
[ ] Space+Ctrl+Caps Lock = Enter tanpa Ctrl; tekan Space lebih dahulu.
[ ] Uji Alt/Super+Space+Caps Lock di editor; pastikan menu desktop tidak
    terbuka. Pelepasan sintetis Alt/Super mungkin memicu shortcut desktop.
[ ] Space dulu, baru Ctrl/Alt/Super, kemudian mirror key. Misal Space+Ctrl+q
    = Ctrl+P; amati shortcut di editor aman. Ctrl+Space jika Ctrl lebih dulu
    sengaja selalu memicu toggle, seperti AHK.
[ ] Uji Shift+Caps Lock saat aktif lalu suspend; Caps Lock biasa kembali native.
[ ] Tahan huruf mirror sampai repeat; suspend dari tray saat tombol masih
    ditahan; pastikan repeat berhenti. Lepas semua tombol, resume.
[ ] Cabut receiver ketika Space atau Shift ditahan; keyboard laptop tetap
    normal; pasang receiver kembali.
[ ] Tekan kombinasi emergency stop: Shift kiri + Shift kanan + Esc.
[ ] Stop, Start, Quit; Start on login setelah pengujian selesai.
[ ] Periksa system tray Active (2) saat kedua keyboard terhubung.

## Batasan dan keputusan desain
- Paket belum diuji dengan perangkat input fisik atau sesi Cinnamon di
  lingkungan build. Hasil simulasi bukan jaminan kompatibilitas hardware.
- Lampu LED Caps/Num Lock fisik belum disinkronkan oleh virtual keyboard.
- Ctrl+Space selalu reserved selama Active/Suspended, termasuk bila modifier
  lain ditahan; Stop/Quit mengembalikannya ke sistem. Ini perilaku inti AHK.
- AHK Space-on-release dapat memicu mirror tanpa sengaja saat pengetikan cepat
  bila Space masih ditekan sewaktu huruf berikutnya ditekan. Tidak diubah
  ke mode berbasis timeout karena akan mengubah cara pengetikan asli.
- Mapping ditentukan pada key-down sampai key-up, agar pengulangan tetap
  konsisten dan tidak menghasilkan release yang salah. Perubahan mode
  membatalkan chord lama. Alt/Super/shortcut bergantung konfigurasi desktop.
- Non-US layout dan NKRO/ghosting keyboard hardware tidak dijamin.
- Penggantian perangkat saat tombol ditekan masih punya jendela race kecil
  pada level evdev; keyboard yang sedang memiliki key down tidak di-grab.
- Stop/Quit melepaskan grab. Jika service tidak responsif, gunakan
  sudo systemctl stop dv0-mirror-qwerty.service atau emergency stop bila
  daemon masih dapat membaca event.
