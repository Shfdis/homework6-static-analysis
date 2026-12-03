# Отчёт

## До и после

Black: [до](reports/before/black.txt) — код 123, 12 файлов требовали форматирования, 4 без изменений, `AccountManager.py` не разбирался из-за отступа; [после](reports/after/black.txt) — код 0, 19 файлов без изменений.

Flake8: [до](reports/before/flake8.txt) — 56 замечаний: `E501` 35, `F401` 7, `W292` 7, `F821` 2 (`random`, `timeout`), по одному `E203`, `E305`, `E999`, `E303`, `W293`; [после](reports/after/flake8.txt) — код 0, замечаний нет.

Сложность: [до](reports/before/cognitive.txt) — четыре метода выше порога 7: три в `Account.py` (11, 8, 9), один в `OperationResponse.py` (8); [после](reports/after/cognitive.txt) — код 0.

Pyrefly: [до](reports/before/pyrefly.txt) — 39 ошибок и предупреждение об отсутствующих типах `requests`. Помимо последствий неверного отступа: неизвестные `random` и `timeout`, неверный тип элементов ключа, вызов строки, метод без `self`, строка в `time.sleep`, имя параметра `deposit`, неверные вызовы `OperationException`; [после](reports/after/pyrefly.txt) — код 0, `0 errors`.

Vulture: [до](reports/before/vulture-src.txt) — ошибка разбора `AccountManager.py`, неиспользуемые импорты и методы, недостижимые ветви; также имена публичного API, вызовы которых не видны при анализе одного `src`; [после](reports/after/vulture-src.txt) — код 0, замечаний нет.

Bandit: [до](reports/before/bandit-src.txt) — 12 замечаний: `B113` 6, `B311` 1, `B403` 1, `B404` 1, `B501` 1, `B602` 2. Из-за ошибки разбора `AccountManager.py` исходный результат неполный; [после](reports/after/bandit-src.txt) — код 0, `No issues identified`, без фильтра по уровню.

Pytest: [до](reports/before/pytest.txt) — четыре ошибки сбора из-за отступа в `AccountManager.py`; [после](reports/after/pytest.txt) — код 0, 71 тест пройден.

## Исправления

`AccountManager.py`: исправлены отступы и передача `OperationResponse` в `OperationException`; повторяющиеся проверки ответов вынесены в отдельные методы. Сессия `0` принимается при регистрации и выходе.

`Account.py`: удалена генерация ключа: результат не использовался, код обращался к отсутствующему `random`, генератор был предсказуемым. Повторяющиеся ветви обработки ответов объединены, недостижимый код удалён. Публичные операции и коды ответов сохранены.

`OperationResponse.py`: исправлен вызов строки как функции, удалены неиспользуемые импорты, `helper_function` и недостижимые ветви, уточнены типы констант. Формат сериализации сохранён. `pickle.dumps` записывает данные, для чтения используется `javaobj`; `pickle.loads` нет. Поэтому `B403` исключён в `bandit.yaml`.

`ApiClient.py`: у HTTP-запросов добавлено ограничение времени, восстановлена проверка TLS; удалены недостижимый код с `timeout` и `time.sleep`, а также неиспользуемый `ping_server`. Имя аргумента `deposit(..., amount=...)` согласовано в интерфейсе; адреса запросов и JSON сохранены.

`ping` по-прежнему проверяет ICMP. `subprocess.run` вызывает найденный `ping` без оболочки, `host` передаётся отдельным аргументом после `--`, время ограничено. `retry_count` задаёт число попыток, минимум одна сохраняет исходное поведение. `B404` и `B603` исключены в `bandit.yaml`: в `src` только этот вызов `subprocess`.

`Client.py`: удалён неиспользуемый `get_account_manager`. Остальной код и тесты отформатированы Black.

Тесты: удалены 32 неиспользуемые переменные, исправлена опечатка `activeSession`; две проверки номера сессии принимают `0`. Java открывает порт до регистрации маршрутов; ожидание ответа `/register` устранило два HTTP 404 в CI. POST с `{}` не создаёт учётную запись. При отсутствии Java тест завершается ошибкой; время остановки процесса ограничено.

`.flake8`: длина строки 88 как у Black, исключён конфликтующий с ним `E203`; `CCR001` проверяется отдельно с порогом 7.

`vulture_whitelist.py`: публичные `Client`, `ApiClient.ping`, `IAuthorizationSource.ping` и восемь констант `OperationResponse`, вызовы которых не видны при анализе одного `src`.

`requirements-analysis.txt` фиксирует версии анализаторов и типы `requests`. Исходные `pyrefly.toml`, `pytest.ini`, `requirements.txt` не изменены. `.gitignore` исключает локальное окружение, временные файлы, файлы IDE и создаваемые сервером БД.

## Анализ tests/

Vulture: [до](reports/before/vulture-tests.txt) 117 находок; удалены 32 неиспользуемые переменные (`encoded_password` 28, `encodedIncorrect` 3, `manager` 1) и исправлена опечатка. [После](reports/after/tests-analysis.txt) осталось 84 ложных срабатывания: `return_value` 78 и `side_effect` 5 используются `unittest.mock`, `server_for_tests` 1 вызывается pytest.

Bandit: [до](reports/before/bandit-tests.txt) 182 находки; устранены два `B110` и один `B607`. [После](reports/after/tests-analysis.txt) осталось 179: `B101` 142 — утверждения тестов, `B105` 33 — вымышленные пароли, `B311` 2 — имена тестовых пользователей, `B404` и `B603` — запуск локального JAR без оболочки.

## CI

Workflow запускается на `push` и `pull_request`: устанавливает зависимости и Java, затем по порядку запускает Black, Flake8, проверку сложности, Pyrefly с исходным `pyrefly.toml`, Vulture, Bandit и pytest. `scripts/run_check.py` сохраняет полный вывод и код возврата каждого шага.

`scripts/analyze_tests.py` отдельно проверяет `tests/`: коды Vulture 3 и Bandit 1 сохраняются в отчёте, шаг принимает только перечисленные выше типы находок. Отчёт публикуется в GitHub Step Summary и загружается как artifact.
