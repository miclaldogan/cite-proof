# cite-proof

**Kaynağın gerçekten bunu söylüyor mu?** Makale, tez ya da proje önerisindeki atıfları kaynakların tam metniyle karşılaştıran bir Claude Code skill'i. Her karar için sayfayı ve cümleyi gösterir. [English](README.md)

![Solda kısmen desteklenen atıf, sağda kaynakta işaretlenmiş cümle](docs/demo.png)

```bash
npx skills add miclaldogan/cite-proof
```
[uv](https://docs.astral.sh/uv/) gerekir. Sonra:
```text
oneri.pdf içindeki atıfları kontrol et
Kaynağa fazla yakın cümle var mı?
Bu benim kendi yazım: odev.docx. C07'yi benim tarzımda düzenle.
```

- DOI kaydı, başlık uyumu ve geri çekilme kontrolü; açık erişimli PDF'leri indirme
- Alıntı o sayfada bulunamazsa kararı reddetme
- Tırnaksız kopya ve yakın ifade uyarısı
- Cümleye tıklayınca kaynaktaki işaretli yere giden PDF
- **Sen yaz, o düzenlesin:** 1500+ karakterlik kaba metnini verirsin, cümlelerin korunarak düzenlenir; `retain` artık sana ait olmayan cümleleri gösterir
- Sayı, atıf ve alıntı koruması
- İstersen Claude Code mesajlarından yerel ve özel yazı örneği (`harvest.py`); süzgeç kusursuz değildir, sonucu oku

**Sınırlar:** Yalnızca verilen kaynaklarla karşılaştırır, Turnitin değildir. Çeviri intihali script ile bulunmaz, okuma ister. AI dedektörü ya da benzerlik puanı vaat etmez, kopya metni gizlemez. Kararların doğruluğu henüz ölçülmedi. Rapor kaynak sayfaları içerir, yayımlama.
