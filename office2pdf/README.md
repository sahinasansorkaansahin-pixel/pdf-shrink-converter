# Office2PDF — Gotenberg on Cloud Run

Converts Office documents (DOCX, XLSX, PPTX), HTML, TXT, CSV, EPUB and more
to PDF using [Gotenberg](https://gotenberg.dev) (LibreOffice-based, pixel-faithful).

## Endpoint

`POST https://office2pdf-<hash>-<region>.run.app/forms/libreoffice/convert`

- Content-Type: `multipart/form-data`
- Field `files`: the document (max ~50 MB on Cloud Run)
- Optional form fields: `paperWidth`, `paperHeight`, `landscape`, `nativePageRanges`, `exportFormFields`
- Response: `application/pdf` binary

Example:

```bash
curl -X POST "https://<SERVICE_URL>/forms/libreoffice/convert" \
  -F "files=@report.docx" \
  -o report.pdf
```

## Deploy (manual, one-time)

```bash
gcloud run deploy office2pdf \
  --image gotenberg/gotenberg:8 \
  --region europe-west1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --timeout 300 \
  --project <YOUR_GCP_PROJECT>
```

Or push to `main` — `.github/workflows/deploy-office2pdf.yml` deploys
automatically when `office2pdf/**` changes (requires repo secrets:
`GCP_SA_KEY`, `GCP_PROJECT_ID`, `GCP_REGION`).

## Notes

- Stateless; each request spins LibreOffice conversion (~1-5 s for typical docs).
- Cold starts can take 10-30 s on scale-from-zero; set `--min-instances 1`
  if latency matters (costs a bit, still within free tier for low traffic).
- Files are processed in memory and never persisted.
