# Unit Testing Lab

Лабораторная работа по модульному тестированию модуля складского учёта `src/inventory.py`.

## Структура

```
unit-testing-lab/
├── src/
│   ├── __init__.py
│   └── inventory.py          # тестируемый модуль
├── tests/
│   ├── __init__.py
│   └── test_inventory.py     # тесты (32 функции, 46 случаев с учётом parametrize)
├── docs/screenshots/         # скриншоты для отчёта
├── .github/workflows/tests.yml  # CI (GitHub Actions)
├── requirements.txt
├── pytest.ini
├── .coveragerc
├── .gitignore
├── README.md
└── REPORT.md                 # отчёт по лабораторной
```

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
pytest --cov=src --cov-report=term-missing
```

Отдельные запуски:

```bash
pytest -k "discount"
pytest tests/test_inventory.py::test_remove_unknown_item_raises -v
```

## Отчёт о покрытии

Команды генерации:

```bash
pytest --cov=src --cov-report=term-missing --cov-fail-under=85   # консоль
pytest --cov=src --cov-report=xml                                # coverage.xml
pytest --cov=src --cov-report=html                               # htmlcov/index.html
```

**Текущее покрытие: 100 %** (строки 50/50, ветви 24/24). Результат прогона: 44 passed, 2 xfailed.

![HTML-отчёт о покрытии](docs/screenshots/htmlcov_index.png)

**Непокрытые участки:** нет. Все строки и все ветви `src/inventory.py` выполняются тестами,
исключений через `pragma: no cover` не добавлялось.

Два теста помечены `xfail(strict=True)`. Это найденные дефекты модуля, а не пробелы в покрытии
(подробно в `REPORT.md`):

- `Item` принимает цену `NaN`, потому что проверка `price < 0` её пропускает;
- `Inventory.add()` перезаписывает `quantity` у переданного объекта `Item`.

## CI

`.github/workflows/tests.yml` запускает тесты на каждый push и pull request, проверяет порог
`--cov-fail-under=85` и публикует `coverage.xml` как артефакт сборки.
