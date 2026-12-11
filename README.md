# Pixel Pink · todolistpy

Türkçe, pixel art tasarımlı bir görev panosu. Görevleri kategorilere ayır, öncelik ve son tarih ekle, bugün yapılacakları ve gecikenleri filtrele. 25 dakikalık odak sayacı duraklatılabilir. Kalp maskotu tamamlanan görevleri animasyonla kutlar.

[Web uygulamasını aç](https://pixel-pink-cyan.vercel.app/)

## Python masaüstü uygulaması

### Windows’a kur

Python 3.10 veya üzeriyle proje dizininden PowerShell’de çalıştır.

~~~powershell
.\scripts\install-windows.ps1
~~~

Betik `Pixel Pink.exe` dosyasını paketler, geçerli Windows kullanıcısı için kurar ve masaüstüne **Pixel Pink** kısayolunu ekler. Hazır bir `Pixel Pink.exe` dosyan varsa `-ExecutablePath` ile kurabilirsin. Yalnızca paketi üretmek için `-BuildOnly` kullan. Oluşan dosya `.desktop-build/dist` dizinindedir.

### Kaynak koddan çalıştır

Python 3.10 veya üzeriyle proje dizininde çalıştır.

~~~sh
python -m pip install -r requirements.txt
python main.py
~~~

Görevler işletim sisteminin Pixel Pink uygulama verileri dizinindeki SQLite dosyasında saklanır.

Görevler kalp kutucuklu kartlarda listelenir: kalbe tıklayınca dolar, kıvılcım saçar ve görevin üstü çizilir. Kalp maskotuna tıklarsan seninle konuşur, görev tamamlayınca zıplayıp kutlar. Klavyede ↑/↓ ile görev seç, Boşluk ile tamamla, Enter ile düzenle, Delete ile sil. Tüm animasyonları pencerenin üstündeki **Animasyon** seçeneğiyle durdurabilirsin.

## Web uygulaması

Node.js 22 ile aynı dizinde çalıştır.

~~~sh
npm ci
npm run dev
~~~

[Yerel panoyu aç](http://127.0.0.1:5173/). Geliştirme sunucusu görevlere .data/pixel-pink.sqlite dosyasından erişir. Vercel’de görevler Turso SQLite’ta tutulur ve pano aynı tarayıcıdaki çerezle açılır. Masaüstü ve web uygulamalarının panoları ayrıdır.

Vercel kurulumu için projeyi Vite olarak içe aktar ve [Turso veritabanını](https://vercel.com/marketplace/tursocloud/database) bağla. Üretim ortamında TURSO_DATABASE_URL ve TURSO_AUTH_TOKEN ayarlanır.
