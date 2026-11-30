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

Windows PowerShell’de aynı komutu `./.venv/Scripts/python.exe main.py --output-dir runs/deneme` olarak çalıştır. Yalnızca CSV ve JSON raporları gerekiyorsa komuta `--no-plots` ekle. Ayrı klasör seçildiğinde `results/` altındaki örnek dosyalara yazılmaz.

Sanal ortamın Python yorumlayıcısıyla `-m unittest discover -s tests -v` komutunu çalıştırarak temizleme ve rapor üretimini test edebilirsin.

## Çıktılar

- [Temiz veri](results/penguins_clean.csv) ve [veri kalitesi raporu](results/data_quality.json)
- [Ölçüm özeti](results/measurement_summary.csv), [tür bazında özet](results/species_summary.csv) ve [korelasyon tablosu](results/correlations.csv)
- [Tür sayıları](results/species_counts.png), [ölçüm histogramları](results/measurement_distributions.png), [saçılım grafiği](results/flipper_vs_mass.png) ve [korelasyon haritası](results/correlations.png)

## Veri kaynağı

Horst, A. M., Hill, A. P. ve Gorman, K. B. (2020). *palmerpenguins: Palmer Archipelago (Antarctica) penguin data*. Veri CC0 koşullarıyla dağıtılır. Özgün CSV pakete dahil. [Proje ve lisans](https://allisonhorst.github.io/palmerpenguins/) · [Kaynak CSV](https://github.com/allisonhorst/palmerpenguins/blob/main/inst/extdata/penguins.csv)
