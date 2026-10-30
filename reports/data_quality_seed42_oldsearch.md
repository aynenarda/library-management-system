# Data quality report (seed 42, old search)

| Measure | Hand-written | Faker | Faker + edge cases |
|---|---|---|---|
| Books / members / loans | 5 / 3 / 3 | 100 / 50 / 258 | 109 / 56 / 258 |
| Books valid % | 100.0 | 100.0 | 100.0 |
| Members valid % | 100.0 | 100.0 | 100.0 |
| Loans valid % (replay) | 100.0 | 100.0 | 100.0 |
| Rejection reasons | - | - | - |
| Unique titles % | 100.0 | 99.0 | 99.1 |
| Names with Turkish letters % | 0.0 | 42.0 | 42.4 |
| Names with a title prefix (Dr., Bayan...) % | 0.0 | 14.7 | 15.2 |
| Year range | 1988-2009 | 1477-2024 | 1450-2026 |
| Title length range | 10-26 | 2-46 | 1-200 |
| E-mails on reserved domains % | 100.0 | 100.0 | 100.0 |
| E-mails on real providers | 0 | 0 | 0 |
| Late returns | 1 | 120 | 120 |
| Fee cap (50 TL) reached | 0 | 23 | 23 |
| Members exactly at loan limit | 0 | 2 | 2 |
| Overdue open loans | 0 | 60 | 60 |
| Boundary targets hit | 1/12 | 3/12 | 12/12 |
| Search case mismatches (R8) | 0 | 11 | 14 |

## Boundary targets

| Target | Hand-written | Faker | Faker + edge cases |
|---|---|---|---|
| title length 1 | no | no | yes |
| title length 200 | no | no | yes |
| year 1450 | no | no | yes |
| year = current year | no | no | yes |
| copies 1 | yes | yes | yes |
| copies 20 | no | no | yes |
| name length 2 | no | no | yes |
| name length 100 | no | no | yes |
| dotted capital İ | no | yes | yes |
| dotless ı | no | yes | yes |
| apostrophe in name | no | no | yes |
| '+' in e-mail | no | no | yes |

## Search mismatch examples

- `Arş. Gör. Sıylıhan Akbaş Durmuş` not found with query `ARŞ. GÖR. SIYLIHAN AKBAŞ DURMUŞ`
- `Piran Nurda Dumanlı` not found with query `PIRAN NURDA DUMANLI`
- `Yalın Şener` not found with query `YALIN ŞENER`
- `Öğr. Abdulgazi Kısakürek` not found with query `ÖĞR. ABDULGAZI KISAKÜREK`
- `Tayaydın Atalay Seven` not found with query `TAYAYDIN ATALAY SEVEN`
