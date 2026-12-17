# Security Policy

## Ownership & Reporting
This portal is owned by the **County Government of Garissa** and maintained by the **Directorate of ICT and GIS**.
To report a security issue, broken link, or data discrepancy, please email **james.mukoma@garissa.go.ke**.

## Secrets & API Key Hygiene
- Never commit `.env`, API keys (`GOOGLE_API_KEY` / `GEMINI_API_KEY`), or service-account JSON files into Git.
- All Gemini API calls are proxied server-side through `server.py` (FastAPI) so keys are never exposed in client-side JavaScript.
- Local air-gapped Ollama inference (`http://127.0.0.1:11434`) is supported as an automatic privacy-preserving fallback.
