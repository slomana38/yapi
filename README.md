# [⬇ Yapı 1.3.0 Windows x64 ZIP indir](https://github.com/slomana38/yapi/releases/download/v1.3.0/Yapi-Windows-x64.zip)

<p align="center">
  <img src="nessesary/assets/yapi.png" width="88" alt="Yapı logosu">
</p>

[Alternatif olarak main dalının ZIP dosyasını indir](https://github.com/slomana38/yapi/archive/refs/heads/main.zip)

Yapı, Windows üzerinde çalışan yerel bir satranç analiz uygulamasıdır. Ekrandaki tahtayı okur ve seçtiğiniz motorla analiz eder. Hamleleri siz yaparsınız. Uygulama siteye tıklamaz, hesap veya ağ bağlantısı gerektirmez.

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

**Ayarlar → Analiz motoru** altında Stockfish 19 (varsayılan), Yapı 0.4.0 ve Yapı 0.4.1 düğmelerinden birini seçebilirsiniz. Harici motor dosyası seçimi de korunur. Güç modunu, analiz süresini ve iş parçacığı sayısını aynı bölümden ayarlayabilirsiniz. Seviye ve hedef Elo sınırlaması kullanılabilir. Hedef Elo bu bilgisayarda ölçülmüş bir güç derecesi değildir. Güç sınırlıyken **Tam güç hamlesini göster** seçeneği açılırsa tam güç hamlesi yeşil, sınırlı güç hamlesi kırmızı gösterilir. Değerlendirme beyaz açısından verilir.

Yapı 0.4.1 referans oylamanın seçtiği hamleyi korur. Güç üstünlüğü garanti edilmez. İki Yapı motoru ilk analizde çevrimdışı olarak ayrı ayrı %LOCALAPPDATA%\Yapi\engines altında hazırlanır. Her biri yaklaşık 142 MB alan kullanır. Kaynaklardan yeniden derleme için engines/rebuild.py ve ortak ağ parçaları çevrimdışı kullanılabilir.

## Sınırlamalar ve yerel kayıtlar

Her taş setinde otomatik tanıma garanti edilemez. Animasyonlar, kaplamalar, düşük çözünürlük veya bilinmeyen taş şekilleri düzeltme gerektirebilir. Tek görüntüden hamle sırası ve özel haklar her zaman belirlenemez. Kaybolan hamle geçmişi nedeniyle tekrar ve 50 hamle sayacı tam bilinmeyebilir. Windows ekran yakalama izni isteyebilir. Motoru yalnızca kullanımına izin verilen ortamlarda çalıştırın.

## Lisanslar

Stockfish lisansı `nessesary/.yapi/stockfish/Copying.txt`, kaynak kodu `nessesary/.yapi/stockfish/src` altındadır. Yapı motorlarının kaynak kodu ve lisansı nessesary/.yapi/engines/source ve nessesary/.yapi/engines/Copying.txt altında bulunur. Python lisansı `nessesary/.yapi/python/LICENSE.txt` dosyasındadır. Bağımlılık lisansları Python paketleri içinde bulunur.
