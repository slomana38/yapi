# [⬇ Yapı.exe indir](https://github.com/slomana38/yapi/raw/refs/heads/main/Yap%C4%B1.exe)

<p align="center">
  <img src="Di%C4%9Fer%20%C5%9Feyler/assets/yapi.png" width="88" alt="Yapı logosu">
</p>

GitHub dosyayı `Yapı.exe` adıyla indirir. Uygulamayı çalıştırmak için yalnızca bu dosya yeterlidir. Çift tıklayıp çalıştırın. Kurulum ve Python gerektirmez. EXE dijital olarak imzalanmamıştır. Ayarlar ve kalibrasyon `%LOCALAPPDATA%\Yapi\profil` altında saklanır. `Diğer şeyler` klasörü kaynak kodları ve geliştirme dosyalarını içerir.

> Görünmez el. Her şeyin arkasında o var. (Ali Koç’un meşhur "yapı"sına selam olsun.)

Windows üzerinde çalışan yerel satranç analiz uygulaması. Ekrandaki tahtayı okur, yerel Stockfish motoruyla UCI üzerinden analiz eder. Hamleyi siz yaparsınız. Uygulama siteye tıklamaz, hesap veya ağ bağlantısı kullanmaz.

## ZIP ile açılış (alternatif)

[Windows x64 ZIP dosyasını indir](https://github.com/slomana38/yapi/archive/refs/heads/main.zip). ZIP içeriğinin tamamını bir klasöre çıkarın ve `Diğer şeyler/Baslat.cmd` dosyasına çift tıklayın. İlk açılışta Windows PowerShell, paketlerdeki yerel dosyaları .yapi klasörüne çıkarır. Ağ bağlantısı ve sistem kurulumu gerekmez. Python’u elle kurmanız gerekmez.

## Kullanım

1. Tahta seç’e basıp tahtanın üstüne tıklayın veya kabaca sürükleyin. 8 × 8 kenarları otomatik bulunur. Bulunamazsa seçtiğiniz kare alan kullanılır.
2. Yön Oto ile başlar. Düğmeye basıldıkça Oto → Beyaz altta → Siyah altta → Oto sırasıyla değişir.
3. Yapıyı başlat ile izlemeyi açın. İlk şablon yoksa standart başlangıç konumu otomatik kalibre edilir. Kalibre et ile tema şablonunu yenileyebilirsiniz. Tahtayı görünür tutun.
4. İşaretli kareler ve ok önerilen hamleyi gösterir. Değerlendirme beyaz açısından verilir. Düğme Yapıyı durdur olur. Tahta kapanırsa öneri gizlenir, görünür olduğunda izleme sürer.
5. İlk 1–2 yarım hamle veya kaçırılan iki yarım hamle tek anlamlı biçimde belirlenebiliyorsa otomatik işlenir. Oyun ortasında FEN kopyalamanız gerekmez. Son hamle vurguları yasal hareketlerle karşılaştırılır ve sıra otomatik belirlenir.
6. Sıra belirsizse sonraki hamleyi bekleyin veya ana pencerede Beyaz oynar / Siyah oynar seçimini yapın. Haklar belirsizse Düzelt / FEN penceresinde B beyaz ve S siyah için rok kutularını doğrulayın. Gerekirse geçerken alma hedefini girin, yoksa – bırakın. Taşları düzelt ile taşları elle düzenleyebilirsiniz. FEN kullanımı isteğe bağlıdır. Onayla sonrasında yeniden Başlat’a basın.

Turuncu kareler belirsizdir. Tahtayı açığa çıkarın veya düzeltme penceresinde taş seçip kareye tıklayın. Yeniden tanımada geçmiş tekrarlar ve 50 hamle sayacı bilinmez. ? düğmesi kısa yardımı açar.

## Ayarlar

Üstte tut düğmesi ana pencereyi diğer pencerelerin üzerinde tutar. Açıkken düğme işaretlenir. Tercih anında kaydedilir ve sonraki açılışta geri yüklenir. İzleme devam ederken de değiştirilebilir.

Ayarlar altında Motor seç ile başka bir yerel Stockfish .exe dosyası gösterebilirsiniz. Varsayılan motor uygulama klasöründeki `.yapi/stockfish/stockfish-windows-x86-64-universal.exe` dosyasıdır. Kaydedilmiş motor yolu mevcutsa o tercih korunur.

Tam güç seçeneği motorun güç sınırlamasını kaldırır. Varsayılan analiz süresi 700 ms, iş parçacığı sayısı 1’dir. Seviye 0–20 ve Hedef Elo 1320–3190 seçenekleri gücü sınırlar. Hedef Elo değeri bu bilgisayarda ölçülmüş bir derecelendirme değildir. Seviye ve Elo modlarında toplam sürenin son dörtte biri seçilen hamlenin puanını tam güçle kontrol etmek için kullanılır. Gösterilen puan seçilen hamleye aittir.

Analiz süresi 100–30000 ms arasında ayarlanabilir. İş parçacığı sayısı 1 ile mantıksal işlemci sayısı arasındadır. Kaydet değişiklikleri uygular, Varsayılanlar başlangıç ayarlarını getirir. İzleme açıksa ayarlar kapandığında sürer.

## Sınırlamalar ve yerel kayıtlar

Ahşap tema da kullanılabilir. Açık renkli beyaz taşlar, koyu siyah taşlar ve belirgin biçimde ayrılan iki kare rengi seçin. Şablonlar taş görsellerine, kare boyutuna ve temaya bağlıdır. Animasyon, kaplama, farklı taş setleri veya düşük çözünürlük tanımayı bozabilir. İzleme sırasında birden çok hamle kaçırılırsa konumu elle doğrulayın. Motor puanı santipiyonlardan piyona çevrilir, mat puanı ayrıca gösterilir. Tekrarlanan konumlara bağlı beraberlik geçmişi tam olarak bilinmeyebilir. Yalnızca motor kullanımına izin verilen ortamlarda kullanın.

ayarlar.json seçilen alanı, yönü ve motor yolunu saklar. sablon.npy her site/tema için başlangıç diziliminden alınan kare ve taş görüntülerini ayrı ayrı saklar (en fazla 6). İlk kullanımda standart başlangıç konumunda kalibrasyon gerekir. Tahta tanınmazsa kayıtlı temalar otomatik denenir. Uygulamayı kapatmak izlemeyi ve motoru durdurur.

## Lisanslar

Stockfish lisansı `Diğer şeyler/paketler/stockfish.zip` içindeki Copying.txt ve kaynak kod `src` klasöründedir. Python lisansı `Diğer şeyler/paketler/python.zip` içindeki LICENSE.txt dosyasındadır. Bağımlılık lisansları ilgili paketlerin içinde bulunur.


