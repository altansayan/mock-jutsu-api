# Mock Jutsu — Generator Development SOP

Her yeni generator eklemeden önce bu adımları uygula.
Bu kuralları atlamak = tekrar algoritma bug'ı demek.

## Zorunlu Kontrol Listesi

### 1. Standart Kaynağı Belirt
Her generator dosyasının başındaki docstring'e kaynak ekle:
```python
# Standard: ISO 13616 (IBAN), https://www.swift.com/standards/data-standards/iban
# Standard: ABA Routing, https://www.federalreserve.gov/
# Standard: T.C. Kimlik No, https://tckimlik.nvi.gov.tr/
```

### 1b. Kural Kataloğuna Ekle (ZORUNLU — 2026-12 denetiminden sonra)
`tests/spec/rules_*.py` içine standardın **bütün** kurallarını madde madde yaz:
uzunluk, karakter kümesi, önek/aralık, yasaklı değerler, zorunlu alanlar, iç toplamlar/sayaçlar,
kontrol haneleri, tarih sınırları, locale uyumu. Checksum bunlardan sadece biridir.
- Her `@rule(...)` kaynağını yazar (standart adı + bölüm/URL). Kaynaksız kural yok.
- Kural `mockjutsu`'dan tablo/sabit/yardımcı **import etmez** (döngüsel olur).
- Dış kütüphane kullanıyorsan önce neyi doğruladığını oku (ör. schwifty ulusal BBAN kontrolünü
  yalnızca `validate_bban=True` ile yapar; stdnum CURP'ta gelecek tarihe bakmaz). Kapsamadığı kuralları ayrıca yaz.
- Dış standardı olmayan tip için `no_standard(...)` ile **gerekçe** yaz.
- `tests/test_spec_rules.py::NEGATIVE` listesine kuralın reddetmesi gereken en az bir kötü değer ekle.
- Bilinen hata türüyse `scripts/mutation_check.py` listesine mutasyonunu ekle.
Yeni tip kural olmadan eklenirse `test_every_type_has_rules_or_a_reason` CI'ı kırar.

### 2. Test Vektörü Ekle
`compliance/algorithm_vectors.json` dosyasına en az 2 gerçek-dünya değeri ekle:
- Checksum olan her algoritma için zorunlu
- Gerçek değer kullan (örn. IBM'in CUSIP'i, bilinen geçerli bir IBAN)
- Geçerli VE geçersiz değer ekle
- **Vektör yayımlanmış bir kaynaktan kopyalanır, asla kendi kodumuzla üretilmez.** `reference`
  alanı vektörün geçtiği sayfayı gösterir (kurumun ana sayfası değil). 2026-12'de `pin_block_fmt3`
  ve `rvn` vektörlerinin koddan türetildiği, bu yüzden hatayı hiç yakalayamadığı görüldü.

### 3. Format Contract Ekle
`compliance/format_contracts.json` dosyasına regex ekle:
```json
"my_new_type": {"pattern": "^regex$", "example": "known_valid_value"}
```

### 4. Python Test Ekle
`tests/test_known_vectors.py` dosyasına:
- Vektörleri doğrulayan test
- Generator çıktısının format contract'ı karşıladığını doğrulayan test

### 5. Java Test Ekle
`KnownVectorTest.java` dosyasına:
- Aynı vektörlerle checksum doğrulaması
- Generated output format testi

### 6. Java / JMeter: Standarda Karşı, Python'a Karşı Değil
Java kütüphanesi ve JMeter eklentisi CI'da `scripts/spec/SpecDump.java` ile örnek döker,
`tests/spec/port_check.py` aynı kural kataloğuyla denetler. Python çıktısını "doğru" kabul eden
parite testi kart ağı hatasını iki dile kopyalamıştı. `scripts/parity_check.py` yalnızca yapı
(anahtar kümesi) karşılaştırır — geçerlilik kanıtı değildir.
Yapılandırılmış değerler her dilde **JSON** döner (Java'da Python-repr `{'a': None}` yasak).

### 7. Atlanan Test = Çalışmayan Test
Doğrulama paketlerinde (`test_external_validators`, `test_known_vectors`, `test_spec_rules`)
`importorskip` / `skip` kullanılmaz. CI `MOCKJUTSU_FAIL_ON_SKIP=1` ile koşar; tek bir skip build'i
kırar. (NINO, SNILS, KPP testleri aylarca her koşuda atlanmış ama "doğrulandı" sayılmıştı.)

### 8. Bilinen Açıklar Görünür Kalır
Kaynak bulunamayan ya da karar bekleyen kural ihlalleri `tests/spec/known_gaps.py` içinde gerekçeyle
listelenir. Düzeltilen açık listeden çıkarılmazsa `test_known_gaps_are_still_real` CI'ı kırar.
README'de bir tipe "doğrulandı" demek için kural kataloğunun tamamını geçmesi gerekir.

## Algoritma Hata Kaçırma Kısıtlamaları

```
YANLIŞ: Sadece "doğru format üretiyor mu?" test et
DOĞRU:  Bilinen geçerli değerle checksum doğrula

YANLIŞ: Python'dan Java'ya elle çevir, test etme
DOĞRU:  compliance/ JSON'dan aynı regex'i oku

YANLIŞ: "çalışıyor gibi görünüyor" ile bırak
DOĞRU:  Gerçek-dünya değerini (IBM CUSIP, Apple ISIN) hardcode et
```

## Çok-Alanlı Format Tipleri İçin Ek Kural

ISO 8583 mesajları, MT940, FHIR, EDI gibi iç yapısı olan tiplerde
output-level regex testi YETERSİZDİR.

Her alan ayrı ayrı doğrulanmalı:

```
YANLIŞ: assert 'DE049:0949' in val   # implementation'ı doğrular, standardı değil
DOĞRU:  assert re.match(r'^\d{3}$', de049)  # ISO 8583 n3 standardını doğrular
```

### Çok-alanlı tip eklendiğinde zorunlu testler:

1. **Her alan varlığı**: Bitmap'te bildirilen tüm DE'ler çıktıda var mı?
2. **Her alan değeri standardı karşılıyor mu?** (uzunluk, format, değer aralığı)
3. **Rastgele alanlar gerçekten rastgele mi?** (50 örnekte çeşitlilik kontrolü)
4. **Locale bağımlı alanlar doğru mu?** (TR→949, US→840, DE→978 gibi)

Aynı testler hem Python (test_cardphysics.py) hem Java (FormatValidationTest.java) tarafında yazılmalı.

## Commit Mesajı Formatı

```
feat(generator): add XYZ generator

Standard: ISO XXXX / RFC XXXX / [ulusal kaynak]
Reference: https://...
Algorithm: [tek cümle özet]
Vectors: verified against [kaynak]
```

## Hangi Algoritmalar Test Vektörü Gerektirir?

Checksum olan her şey:
- Vergi numaraları (TCKN, VKN, INN, Steuer-ID, NIR...)
- Finansal (IBAN, CUSIP, ISIN, SEDOL, ABA Routing, Luhn...)
- Kimlik (NHS, NPI, SNILS...)
- Barkod (EAN-13, ISBN, UPC...)
- Telecom (IMEI, ICCID...)
