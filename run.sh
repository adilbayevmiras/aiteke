#!/usr/bin/env bash
# Запуск Айтеке на Mac одной командой:  ./run.sh
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null; then
  echo "Не найден python3. Выполни в Терминале: xcode-select --install   (или поставь Python с python.org)"; exit 1
fi
if [ ! -d .venv ]; then
  echo "→ Создаю виртуальное окружение (один раз)…"
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo "→ Создан файл .env. Открой его (open -e .env), впиши GROQ_API_KEY и запусти ./run.sh снова."; exit 0
fi

# пересобираем базу, если в laws/ есть файлы новее индекса
if ls laws/*.pdf laws/*.docx laws/*.txt >/dev/null 2>&1; then
  if [ ! -f data/index.json.gz ] || [ -n "$(find laws -newer data/index.json.gz \( -name '*.pdf' -o -name '*.docx' -o -name '*.txt' \) | head -1)" ]; then
    echo "→ Собираю базу законов…"
    python scripts/build_index.py
  fi
fi

export PORT="${PORT:-5001}"   # на Mac порт 5000 занят AirPlay
echo "→ Открой в браузере: http://localhost:$PORT"
python app.py
