# Palmer Penguins analiz özeti

## Veri kalitesi

- Ham kayıt: 344
- Analize alınan kayıt: 342
- Elenen kayıt: 2
- Cinsiyeti bilinmeyen ve korunan kayıt: 9
- Ayrıntılar: [veri kalitesi raporu](data_quality.json).

## Türlere göre ölçümler

| Tür | Kayıt | Ort. kütle (g) | Ort. yüzgeç (mm) |
| --- | ---: | ---: | ---: |
| Adelie | 151 | 3700.7 | 190.0 |
| Chinstrap | 68 | 3733.1 | 195.8 |
| Gentoo | 123 | 5076.0 | 217.2 |

## Korelasyon

Tüm türler birlikte: yüzgeç uzunluğu ile kütle arasındaki Pearson r = **0.871**.

| Tür | Kayıt | Tür içi Pearson r |
| --- | ---: | ---: |
| Adelie | 151 | 0.468 |
| Chinstrap | 68 | 0.642 |
| Gentoo | 123 | 0.703 |

Tür içi katsayılar en az üç kayıt ve her iki ölçümde değişkenlik gerektirir.
Genel katsayı türlerin birbirinden farklı ölçüm dağılımlarını da yansıtabilir.
Bu değerler nedensellik göstermez.
