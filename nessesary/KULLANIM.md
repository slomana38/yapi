# Yapı kısa kullanım

1. Ana klasördeki **Yapı.exe** dosyasını aç. Satranç tahtasını Chrome veya Edge'de ayrı bir pencerede açık bırak.
2. **Başlat** düğmesine bas. Yapı görünen tahtalar arasından en büyüğünü seçer. Birden çok tahta varsa **Sonraki** ile bulunan tahtalar arasında geçebilirsin. **Tahta seç** ile alanı elle belirlemek de mümkün.
3. İzlenen alanı tahta çevresindeki çerçeveden ve Yapı içindeki küçük önizlemeden kontrol et. Çerçeve görünür tahtayı işaretler. Gerekirse **Hafıza** bölümünden yanlış öğrenilmiş taş örneklerini sil.
4. Tanıma belirsizse Yapı önce otomatik çözmeyi dener. Gerekirse **Taşları düzelt** ile yalnızca belirsiz kareleri düzelt. Konum doğrulanana kadar hamle önerileri bekletilir.
5. Hamleleri kendin yap. Yapı satranç sitesine tıklamaz ve hamle göndermez. İzlemeyi bitirmek için **Durdur** düğmesine bas.

## Taş tanıma

Yapı taşları yerel olarak tanımaya çalışır. Önceden taş örneği kaydetmeden oyun ortasında da izlemeye başlayabilir. Bazı görünümlerde belirsiz kareleri, tahta yönünü, sıradaki tarafı veya rok ve geçerken alma haklarını doğrulaman gerekebilir. Her taş setinde otomatik tanıma garanti edilemez. Konum doğrulanana kadar öneriler bekletilir.

## Arka planda kullanım

Alt+Tab ile başka uygulamaya geçebilirsin. Satranç penceresi açık kaldığında Yapı görüntüyü izlemeye çalışır. Üstte tutma seçeneği Yapı penceresini önde tutar. Çerçeve tahta üzerinde görünür; satranç hamlesi yapmaz.

Pencere küçültülüp görüntü kesilirse Yapı odağını değiştirmeden pencereyi arkada açmayı dener. Windows veya tarayıcı buna izin vermiyorsa pencereyi kendin aç. Aynı pencerede başka sekmeye geçersen satranç sekmesinin görüntüsü alınamayabilir. Tahta geri geldiğinde Yapı konumu yeniden doğrular. Eski görüntüyle öneri vermemesi için akışın güncel olması gerekir.

Yapı yerel ekran görüntüsü alma iznine ihtiyaç duyabilir. Windows izin sorarsa ilgili pencereyi seç. Her tema veya oyun ortası konumu otomatik tanınamayabilir. Sıra, rok ve geçerken alma hakları kesin belirlenemiyorsa doğrulama istenebilir. Canlı oyunda motor kullanımının platform kurallarına uygunluğunu kontrol et.
## Analiz motoru

Ayarlar → Analiz motoru bölümünden Stockfish 19 (varsayılan), Yapı 0.4.0 veya Yapı 0.4.1 seç. Harici motor dosyası seçimi de kullanılabilir. Yapı 0.4.1 referans oylamanın hamlesini korur. Güç üstünlüğü garanti edilmez. Her Yapı motoru ilk analizde çevrimdışı olarak %LOCALAPPDATA%\Yapi\engines altında hazırlanır ve yaklaşık 142 MB yer kullanır.
