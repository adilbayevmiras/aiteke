# Папка laws/

Сюда кладём тексты законов (PDF, DOCX или TXT). Затем `python scripts/build_index.py` собирает из них поисковую базу `data/index.json.gz`.

## Твои старые файлы работают без переименования

Те 14 файлов, что лежали на старом ноутбуке в `lexai_pilot/laws/` (`trudovoy.pdf`, `gk.pdf`, `adm_rus.pdf`, `nalog_rus.pdf`, `constitution_rus.pdf`, `digital_rus.pdf`, `stroitelniy_rus.pdf` и версии `_kaz`), просто скопируй сюда: AirDrop, флешка или Google Диск.

## Имена для новых файлов

Правило: `имя.pdf` — русская версия, `имя_kaz.pdf` — казахская.

| Файл | Что это |
|---|---|
| `ugolka_rus.pdf` / `ugolka_kaz.pdf` | Уголовный кодекс |
| `upk_rus.pdf` / `upk_kaz.pdf` | Уголовно-процессуальный кодекс |
| `gpk_rus.pdf` / `gpk_kaz.pdf` | Гражданский процессуальный кодекс |
| `semya_rus.pdf` / `semya_kaz.pdf` | Кодекс о браке (супружестве) и семье |
| `predprin_rus.pdf` / `predprin_kaz.pdf` | Предпринимательский кодекс |
| `zemlya_rus.pdf` / `zemlya_kaz.pdf` | Земельный кодекс |
| `zdorove_rus.pdf` / `zdorove_kaz.pdf` | Кодекс о здоровье народа |
| `ekologiya_rus.pdf` / `ekologiya_kaz.pdf` | Экологический кодекс |
| `zhilye_rus.pdf` / `zhilye_kaz.pdf` | Закон о жилищных отношениях |
| `potrebiteli_rus.pdf` / `potrebiteli_kaz.pdf` | Закон о защите прав потребителей |
| `voinskaya_rus.pdf` / `oborona_rus.pdf` | Законы о воинской службе и обороне |

Любой другой файл тоже подхватится: название возьмётся из имени файла.

## Где брать

Только официальные тексты: **adilet.zan.kz** (открой акт → «Скачать»). Бери действующую редакцию. Сканы без текстового слоя не читаются: скрипт напишет «пустой текст».
Уголовный кодекс РК от 3 июля 2014 года № 226-V на Әділет имеет адрес `adilet.zan.kz/rus/docs/K1400000226`.
