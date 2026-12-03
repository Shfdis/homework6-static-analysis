# ДЗ 6

Python 3.12 и Java 21.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-analysis.txt
```

Проверки: `.github/workflows/static-analysis.yml`. Тесты: `.venv/bin/pytest -q` (Java-сервер запускается автоматически).

Отчёт: `report.md`, `reports/`. Фактический вывод GitHub Actions: `static-analysis-report`.
