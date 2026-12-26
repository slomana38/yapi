# [⬇ Yapı 1.2.0 Windows x64 ZIP indir](https://github.com/slomana38/yapi/releases/download/v1.2.0/Yapi-Windows-x64.zip)

<p align="center">
  <img src="nessesary/assets/yapi.png" width="88" alt="Yapı logosu">
</p>

[Alternatif olarak main dalının ZIP dosyasını indir](https://github.com/slomana38/yapi/archive/refs/heads/main.zip)

Yapı, Windows üzerinde çalışan yerel bir satranç analiz uygulamasıdır. Ekrandaki tahtayı okur ve Stockfish ile analiz eder. Hamleleri siz yaparsınız. Uygulama siteye tıklamaz, hesap veya ağ bağlantısı gerektirmez.

> Görünmez el. Her şeyin arkasında o var. (Ali Koç’un meşhur "yapı"sına selam olsun.)

## Açılış

ZIP içeriğinin tamamını bir klasöre çıkarın. **Yapı.exe** dosyasına çift tıklayın. Yanındaki **nessesary** klasörünü birlikte tutun. Python ve Stockfish bu klasörde bulunur. EXE dijital olarak imzalanmamıştır. Ayarlar ve öğrenilen örnekler yerel kullanıcı verilerinde saklanır.

## Kullanım

1. Satranç tahtasını Chrome veya Edge'de ayrı bir pencerede açık bırakın. **Yapıyı başlat** düğmesine basın. Yapı görünen en büyük tahtayı seçmeye çalışır.
2. Birden fazla tahta varsa **Sonraki** ile geçiş yapın. **Tahta seç** ile alanı elle belirleyebilirsiniz. Çerçeve ve mini önizleme izlenen alanı gösterir.
3. Yapı taşları yerel olarak tanımaya çalışır. Önceden örnek kaydetmeden oyun ortasında da başlayabilir. Yeni oyunlarda yön ve sıra yeniden değerlendirilir. Gerekirse **Taşları düzelt** ile belirsiz kareleri düzeltin. **Hafıza** bölümünden yanlış öğrenilen örnekleri silebilirsiniz.
4. Tahta yönü, sıradaki taraf, rok veya geçerken alma hakları belirsizse istenen bilgiyi doğrulayın. FEN kopyalamak zorunlu değildir. Konum doğrulanana kadar öneriler gizlenir.
5. **Durdur** izlemeyi kapatır. Hamleleri kendiniz yapın.

## Arka planda izleme

Alt+Tab ile başka uygulamaya geçebilirsiniz. Yapı seçilen pencereyi izlemeye çalışır. **Üstte tut** ana pencereyi önde tutar ve tercihi kaydeder. Pencere küçültülüp görüntü kesilirse Yapı odağı değiştirmeden arkada açmayı dener. Windows veya tarayıcı görüntü sağlamazsa pencereyi geri açmanız gerekebilir. Aynı pencerede başka sekmeye geçilirse satranç görüntüsü alınamayabilir. Görüntü geri geldiğinde konum yeniden doğrulanır.

## Motor ayarları

**Ayarlar** bölümünde yerel Stockfish dosyasını, güç modunu, analiz süresini ve iş parçacığı sayısını seçebilirsiniz. Seviye ve hedef Elo sınırlaması kullanılabilir. Hedef Elo bu bilgisayarda ölçülmüş bir güç derecesi değildir. Güç sınırlıyken **Tam güç hamlesini göster** seçeneği açılırsa tam güç hamlesi yeşil, sınırlı güç hamlesi kırmızı gösterilir. Değerlendirme beyaz açısından verilir.

## Sınırlamalar ve yerel kayıtlar

Her taş setinde otomatik tanıma garanti edilemez. Animasyonlar, kaplamalar, düşük çözünürlük veya bilinmeyen taş şekilleri düzeltme gerektirebilir. Tek görüntüden hamle sırası ve özel haklar her zaman belirlenemez. Kaybolan hamle geçmişi nedeniyle tekrar ve 50 hamle sayacı tam bilinmeyebilir. Windows ekran yakalama izni isteyebilir. Motoru yalnızca kullanımına izin verilen ortamlarda çalıştırın.

## Lisanslar

Stockfish lisansı `nessesary/.yapi/stockfish/Copying.txt`, kaynak kodu `nessesary/.yapi/stockfish/src` altındadır. Python lisansı `nessesary/.yapi/python/LICENSE.txt` dosyasındadır. Bağımlılık lisansları Python paketleri içinde bulunur.
