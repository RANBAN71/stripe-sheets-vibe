# Stripe Webhook Microservice 🚀

Микросервис на Python (FastAPI), который принимает вебхуки от Stripe (событие `charge.succeeded`) и автоматически записывает данные о продажах в Google Таблицу.

## 🛠 Технологический стек

- **FastAPI** — современный веб-фреймворк
- **Uvicorn** — ASGI сервер
- **Stripe SDK** — интеграция с платежами
- **gspread** — работа с Google Sheets API
- **python-dotenv** — управление переменными окружения

## 📦 Установка

### 1. Клонируйте репозиторий
```bash
git clone <your-repo-url>
cd stripe-vibe
```

### 2. Установите зависимости
```bash
pip install -r requirements.txt
```

### 3. Настройте переменные окружения

Создайте файл `.env` в корне проекта:

```env
# Stripe
STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_signing_secret_here

# Google Sheets
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/your_spreadsheet_id/edit

# Для локальной разработки используйте service_account.json файл
# Для деплоя на Render добавьте GOOGLE_CREDENTIALS_JSON (см. ниже)
```

### 4. Настройте Google Sheets

#### Локальная разработка:
1. Создайте Service Account в [Google Cloud Console](https://console.cloud.google.com/)
2. Скачайте файл `service_account.json` и поместите в корень проекта
3. Дайте доступ к вашей таблице email из поля `client_email` в JSON

#### Деплой на Render:
Добавьте переменную окружения `GOOGLE_CREDENTIALS_JSON` со всем содержимым файла `service_account.json` как строку.

### 5. Подготовьте Google Таблицу

Добавьте заголовки в первую строку:
| Timestamp | Charge ID | Amount | Currency | Email | Description | Payment Method | Status |

## 🚀 Запуск

### Локально
```bash
python main.py
```

Или через uvicorn:
```bash
uvicorn main:app --reload --port 8000
```

### На Render
1. Создайте новый Web Service
2. Подключите GitHub репозиторий
3. Добавьте переменные окружения (см. раздел Configuration)
4. Render автоматически использует `Procfile` для запуска

## 🔗 API Эндпоинты

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/` | Проверка статуса сервиса |
| GET | `/health` | Детальная проверка подключений |
| POST | `/webhooks/stripe` | Эндпоинт для Stripe webhooks |
| POST | `/test/add-sale` | Тестовое добавление записи (только для отладки) |

## ⚙️ Настройка Stripe Webhooks

### Для локального тестирования (Stripe CLI):
```bash
# Установите Stripe CLI
winget install Stripe.StripeCLI

# Войдите
stripe login

# Перенаправьте вебхуки
stripe listen --forward-to localhost:8000/webhooks/stripe

# Создайте тестовое событие
stripe trigger charge.succeeded
```

### Для продакшена:
1. Откройте [Stripe Dashboard → Webhooks](https://dashboard.stripe.com/webhooks)
2. Нажмите "Add endpoint"
3. URL: `https://your-render-app.onrender.com/webhooks/stripe`
4. Выберите событие: `charge.succeeded`
5. Скопируйте "Signing secret" и добавьте в переменные окружения

## 🔐 Безопасность

- ✅ Все секретные ключи хранятся в `.env` (не коммитятся в Git)
- ✅ Вебхуки верифицируются через `STRIPE_WEBHOOK_SECRET`
- ✅ `service_account.json` добавлен в `.gitignore`
- ✅ Поддержка переменной окружения для Google credentials

## 📋 Configuration для Render

Добавьте следующие переменные окружения в Render:

```
STRIPE_SECRET_KEY=sk_live_your_live_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/your_id/edit
GOOGLE_CREDENTIALS_JSON={"type":"service_account","project_id":"..."}
```

**Важно:** `GOOGLE_CREDENTIALS_JSON` должен содержать весь JSON из `service_account.json` как одну строку.

## 📝 Структура проекта

```
stripe-vibe/
├── main.py                 # Основное приложение FastAPI
├── requirements.txt        # Python зависимости
├── Procfile               # Конфигурация для Render
├── .env                   # Переменные окружения (локально)
├── .gitignore            # Исключения для Git
├── service_account.json   # Google credentials (только локально)
└── README.md             # Документация
```

## 🧪 Тестирование

```bash
# Проверка здоровья сервиса
curl http://localhost:8000/health

# Тестовое добавление записи
curl -X POST http://localhost:8000/test/add-sale
```

## 📄 Лицензия

MIT

## 💡 Дополнительная информация

- [Stripe Webhooks Documentation](https://stripe.com/docs/webhooks)
- [Google Sheets API](https://developers.google.com/sheets/api)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Render Deployment Guide](https://render.com/docs/web-services)
