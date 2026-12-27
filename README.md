# PDF Shrink Converter — Firebase Function

PDF → TXT / CSV / DOCX / XLSX dönüştürme servisi.

## Mimari

- `POST /convert?format=txt|csv|docx|xlsx` — body: ham PDF byte'ları
- `pdfplumber` ile metin + tablo çıkarımı (tamamen offline, sunucuda)
- `python-docx` → DOCX (paragraf + gerçek Word tabloları)
- `openpyxl` → XLSX (hücre grid'i)
- Limit: 25 MB PDF (Spark free tier RAM/time sınırı)

## Kurulum (bir kez)

```bash
npm install -g firebase-tools   # veya: scoop install firebase-cli / winget
firebase login
firebase projects:create pdf-shrink-converter --display-name "PDF Shrink Converter"
# .firebaserc içindeki projeyi kendi ID'nle değiştir
firebase deploy --only functions
```

Deploy sonrası URL:
```
https://<region>-<project>.cloudfunctions.net/convert?format=txt
```

## Test (lokal)

```bash
cd functions
pip install -r requirements.txt
functions-framework --target convert --port 8080
curl -X POST "http://localhost:8080/?format=txt" --data-binary @ornek.pdf -o cikti.txt
```

## Android entegrasyonu (sonraki adım)

App tarafında Retrofit/OkHttp POST → `Content-Disposition` dosya adıyla
`CreateDocument`/cache'e yaz. Offline-first app olduğu için bu özellik
**yalnızca internet varken** çalışır; UI'da "Çevrimiçi çevirici" olarak
etiketlenmeli.
