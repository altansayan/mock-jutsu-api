"""Rules that still fail on purpose — each with the reason. Shared by test_spec_rules and port_check."""

# (type, rule id) → reason. Strict gaps must fail at least once in every run.
KNOWN_GAPS = {
    ("mersis", "mersis"): ("strict", "MERSİS iç yapısı resmî olarak yayımlanmamış; kaynak bulunana kadar değiştirilmedi"),
    ("sgk", "sgk"): ("strict", "SGK 26 haneli sicil yapısının alan uzunlukları tam teyit edilemedi; kaynak bekliyor"),
    ("vat_number", "locale"): ("strict", "ABD'de KDV yok — hata mı fırlatılsın, kaldırılsın mı: ürün kararı bekliyor"),
    ("timestamp_iso", "iso"): ("strict", "ISO 8601 yerel saat (ofsetsiz) — RFC 3339 değil; çıktı biçimi değişikliği ayrı karar"),
    ("credit_score", "range"): ("strict", "Tip tasarım gereği FICO 300–850; DE (SCHUFA) ölçeği desteklenmiyor"),
    ("coordinates", "bbox"): ("loose", "Ülke sınırı değil sınırlayıcı kutu kullanılıyor (gerçekçilik, düşük)"),
}
