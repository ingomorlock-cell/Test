# XOVI Keyword Monitoring (v5.21.0)

Erweiterung des Retourenking SEO Tools: **5000 oder 10000 Keywords** statt 1000.

## Problem (v5.20.x)

- XOVI API-Abruf war auf **1000 Keywords** begrenzt
- CSV-Import (`export-Rankings-*.csv`) mit **3000+ Keywords** wurde gespeichert, aber die **Analyse nutzte nur die 1000 API-Keywords**
- High-Volume-Begriffe wie `retouren`, `mytoys`, `sonderposten` fehlten in der Analyse

## Lösung (v5.21.0)

| Modus | Limit | Beschreibung |
|-------|-------|--------------|
| **API** | 5000/10000 | Paginierung via `skip` (1000 pro Request) |
| **CSV-Import** | 5000/10000 | Vollständiger XOVI Rankings-Export |
| **Merged** | 5000/10000 | CSV + API zusammengeführt, beste Position pro Keyword |

## Konfiguration

```bash
export XOVI_API_KEY="dein-api-key"
export XOVI_KEYWORD_LIMIT=5000   # oder 10000
export XOVI_URLPATTERN="*.retourenking.de/*"
export XOVI_SENGINE="google.de"
export XOVI_PREFER_CSV=true      # CSV bei gleicher Position bevorzugen
```

## CLI

```bash
pip install -r requirements.txt

# CSV + API (empfohlen)
python -m retourenking_seo_tool.cli \
  --csv export-Rankings-20260706053501.csv \
  --limit 5000 \
  -o xovi_snapshot.json

# Nur CSV (ohne API-Key)
python -m retourenking_seo_tool.cli \
  --csv-only \
  --csv export-Rankings-20260706053501.csv \
  --limit 10000

# Nur API
python -m retourenking_seo_tool.cli --api-only --limit 5000
```

## Integration ins bestehende SEO Tool

Ersetze den bisherigen XOVI-Schritt im Audit (`complete_audit_session.steps` → `xovi`):

```python
from retourenking_seo_tool.xovi import XoviMonitorService
from retourenking_seo_tool.config import XoviConfig

config = XoviConfig(keyword_limit=5000)  # oder 10000
service = XoviMonitorService(config)

result = service.run(
    csv_path="data/import/export-Rankings-latest.csv",
    use_api=True,
    use_csv=True,
)

# In Mega-Export / Audit einbinden:
audit_results["xovi"] = result["xovi"]
data_imports["xovi"] = result["data_import"]
```

### Alte Konstante ersetzen

Suche im bestehenden Tool nach:

```python
XOVI_LIMIT = 1000
# oder
limit = 1000
```

Ersetze durch:

```python
from retourenking_seo_tool.config import XoviConfig
limit = XoviConfig().keyword_limit  # 5000 default
```

## XOVI API Credits

`getKeywords`: ca. **25 Credits pro 100 Zeilen**

| Limit | Pages | ~Credits |
|-------|-------|----------|
| 1000 | 1 | 25 |
| 5000 | 5 | 125 |
| 10000 | 10 | 250 |

## Dateien

```
retourenking_seo_tool/
├── config.py           # XOVI_KEYWORD_LIMIT, API settings
├── cli.py              # Kommandozeile
└── xovi/
    ├── api_client.py   # Paginierter API-Abruf
    ├── csv_importer.py # export-Rankings-*.csv
    ├── analyzer.py     # Kategorisierung + Merge
    ├── service.py      # Background-Service
    └── models.py       # Datenmodelle
```
