# Palmer Penguins veri analizi ve görselleştirme

Palmer Takımadaları'ndaki üç penguen türünün fiziksel ölçümlerini Pandas, NumPy ve Matplotlib ile inceleyen keşifsel veri analizi.

## Veri temizleme

- Kaynakta **344 gözlem** var. Fiziksel ölçümleri eksik olan 2 kayıt elendi ve **342 gözlem** kaldı.
- Kategori değerlerindeki baştaki ve sondaki boşluklar temizlendi. Geçerli fiziksel ölçümleri olan ve cinsiyeti bilinmeyen 9 gözlem **unknown** etiketiyle korundu.
- Tam tekrar taramasında 0 kayıt bulundu. Veri setinde birey kimliği bulunmadığı için aynı ölçüm kombinasyonları otomatik silinmez.

## Bulgular

- Gentoo türünde ortalama vücut kütlesi **5076,0 g**, ortalama yüzgeç uzunluğu **217,2 mm**. İki ortalama da incelenen üç tür içinde en yüksek.
- Türler birlikte ele alındığında yüzgeç uzunluğu ve vücut kütlesi arasında pozitif ilişki var (**Pearson r ≈ 0,871**). Farklı türlerin ölçüm dağılımları bu genel ilişkiye katkıda bulunabilir.
- Tür ve ada dağılımları [ada × tür tablosundan](results/island_by_species.csv) incelenebilir. Gözlem sayıları örneklemi özetler.

![Türlere göre yüzgeç uzunluğu ve vücut kütlesi](results/flipper_vs_mass.png)

## Kurulum

Proje klasöründe Python 3.12 ile bir sanal ortam oluştur ve bağımlılıkları yükle. Windows PowerShell komutları aşağıda.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

macOS ve Linux'ta şu komutları çalıştır.

~~~bash
python3.12 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python main.py
~~~

Çıktılar her çalıştırmada **results/** klasörüne yazılır.

Varsayılan çıktıları değiştirmeden deneme çalıştırmak için ayrı bir klasör seçebilirsin:

~~~bash
./.venv/bin/python main.py --output-dir runs/deneme
~~~

Windows PowerShell’de aynı komutu `.\.venv\Scripts\python.exe main.py --output-dir runs/deneme` olarak çalıştır. Yalnızca CSV, JSON ve Markdown raporları gerekiyorsa komuta `--no-plots` ekle. Ayrı klasör seçildiğinde `results/` altındaki örnek dosyalara yazılmaz.

Temizleme ve rapor üretimi testlerini proje klasöründe çalıştır.

Windows PowerShell

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

macOS ve Linux

~~~bash
./.venv/bin/python -m unittest discover -s tests -v
~~~

Açıkça seçilen çıktı klasöründe bu çalıştırmanın üreteceği dosyalardan biri varsa komut mevcut çıktıları koruyarak durur. Üzerine yazmak istiyorsan `--overwrite` ekle. Bu seçenek yalnızca `--output-dir` ile kullanılabilir; varsayılan `results/` davranışı değişmez.

GitHub Actions aynı sabit bağımlılıklarla testleri Linux ve Windows üzerinde ayrı ayrı çalıştırır.

## Kendi CSV dosyanı analiz et

~~~bash
./.venv/bin/python main.py --input verilerim.csv --output-dir runs/kendi-verim
~~~

Windows PowerShell’de aynı seçenekleri `.\.venv\Scripts\python.exe main.py` ile kullan. Dosya UTF-8 ve şu başlıklara sahip olmalı: `species`, `island`, `sex`, `bill_length_mm`, `bill_depth_mm`, `flipper_length_mm`, `body_mass_g`. Ek sütunlar korunur. `sex` sütunundaki boş değerler `unknown` olarak tutulur. Özel bir CSV kullandığında çıktı klasörünü ayrıca belirtmen gerekir; örnek raporlar varsayılan olarak değiştirilmez.

Varsayılan sütun ayırıcı virgül, ondalık işareti noktadır. Excel’den noktalı virgülle ayrılmış ve ondalık virgül kullanan bir dosya aldıysan komuta `--delimiter semicolon --decimal comma` ekle. Sekmeyle ayrılmış dosya için `--delimiter tab` kullan.

## Dosya yazmadan ön kontrol

~~~bash
./.venv/bin/python main.py --input verilerim.csv --validate-only
~~~

`--validate-only` temizleme kurallarını çalıştırır ve veri kalitesi raporunu standart çıktıya JSON olarak yazar. Grafik, CSV veya başka bir dosya oluşturmaz; `--output-dir` gerekmez. Geçerli kayıt yoksa veya dosyada yalnızca sütun başlıkları varsa komut yine JSON raporu yazar ve çıkış kodu 2 olur. Dosya okunamıyorsa veya gerekli sütunlar eksikse komut hata verir.

## Bir çalıştırmayı doğrula

`--manifest` seçeneği analiz çıktılarının yanına `run_manifest.json` ekler. Dosya kullanılan Python ve kütüphane sürümlerini, grafik seçeneğini, girdinin SHA-256 özetini ve bu çalıştırmada üretilen dosyaların SHA-256 özetlerini listeler. Yerel dosya yolları ve veri içeriği rapora eklenmez. Örneğin:

~~~bash
./.venv/bin/python main.py --no-plots --manifest --output-dir runs/dogrulama
~~~

Başka bir çalıştırmanın dosyalarını yeniden analiz etmeden kontrol etmek için:

~~~bash
./.venv/bin/python main.py --verify-manifest runs/dogrulama/run_manifest.json
~~~

Komut listedeki analiz çıktılarını yerinde doğrular. Eksik veya değişmiş dosya varsa hata verir. Özgün CSV dosyasının özetini de karşılaştırmak için dosyayı `--verify-input` ile belirt.

~~~bash
./.venv/bin/python main.py --verify-manifest runs/dogrulama/run_manifest.json --verify-input data/penguins.csv
~~~

Windows PowerShell’de girdi ve çıktı doğrulamasını şu komutla çalıştır.

~~~powershell
.\.venv\Scripts\python.exe main.py --verify-manifest runs/dogrulama/run_manifest.json --verify-input data/penguins.csv
~~~

Girdi doğrulaması dosyanın baytlarını karşılaştırır. CSV başka bir klasörde veya başka bir adla durabilir. Excel’de yeniden kaydetmek, satır sonlarını dönüştürmek ya da dosyanın kodlamasını değiştirmek ölçümler aynı kalsa bile SHA-256 özetini değiştirebilir.

Doğrulama hiçbir dosya oluşturmaz ve manifestin kimden geldiğini doğrulamaz.

## Çıktılar

- [Okunabilir analiz özeti](results/analysis_summary.md): veri kalitesi, tür bazında temel ölçümler ile genel ve tür içi korelasyonlar. Grafikler kapalıyken de üretilir.

- [Temiz veri](results/penguins_clean.csv) ve [veri kalitesi raporu](results/data_quality.json)
- [Ölçüm özeti](results/measurement_summary.csv), [tür bazında özet](results/species_summary.csv) ve [korelasyon tablosu](results/correlations.csv)
- [Tür sayıları](results/species_counts.png), [ölçüm histogramları](results/measurement_distributions.png), [saçılım grafiği](results/flipper_vs_mass.png) ve [korelasyon haritası](results/correlations.png)

`data_quality.json` içindeki `excluded_by_reason` alanı neden başına kaç kaydın elendiğini, `excluded_row_details` ise hangi kaydın hangi nedenlerle elendiğini gösterir. `data_row` başlık hariç, okunan ilk veri kaydı 1 olacak şekilde numaralanır; fiziksel dosya satırı değildir. Bir kayıt birden fazla neden taşıyabilir, bu yüzden neden başına sayılar toplandığında toplam elenen kayıt sayısı aşılabilir. Rapor, elenen kayıtların ham değerlerini içermez.

## Veri kaynağı

Horst, A. M., Hill, A. P. ve Gorman, K. B. (2020). *palmerpenguins: Palmer Archipelago (Antarctica) penguin data*. Veri CC0 koşullarıyla dağıtılır. Özgün CSV pakete dahil. [Proje ve lisans](https://allisonhorst.github.io/palmerpenguins/) · [Kaynak CSV](https://github.com/allisonhorst/palmerpenguins/blob/main/inst/extdata/penguins.csv)
