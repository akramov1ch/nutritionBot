# Nutrition Bot - Ishga tushirish yo'riqnomasi

Ushbu loyiha Telegram bot va ma'lumotlarni boshqarish uchun Web API tizimidan iborat.

## Talablar
Tizimni eng oson va xatosiz ishga tushirish uchun quyidagilar o'rnatilgan bo'lishi kerak:
- **Docker** va **Docker Compose**
- **Google Sheets API credentials** (`google_creds.json`)

## Nega Docker va Redis kerak?
1. **Docker**: Tizim uchta qismdan (Bot/API, PostgreSQL ma'lumotlar bazasi, Redis) iborat. Docker bularning hammasini bitta buyruq bilan, alohida o'rnatishlarsiz sozlab beradi.
2. **Redis**: Telegram botning holatlarini (FSM - Finite State Machine) va tezkor ma'lumotlarni vaqtincha saqlash uchun ishlatiladi.

## Sozlash bosqichlari

### 1. Muhit o'zgaruvchilari (.env)
Loyiha ildizida `.env` fayli mavjudligini tekshiring. Unda quyidagi ma'lumotlar bo'lishi kerak:
- `BOT_TOKEN`: Telegram bot tokeningiz.
- `GOOGLE_SHEET_ID`: Ma'lumotlar sinxronizatsiya qilinadigan Google jadval ID si.
- Baza va Redis sozlamalari (odatda sukut bo'yicha sozlangan).

### 2. Google API ruxsati
`google_creds.json` faylini loyiha papkasiga joylashtiring. Bu fayl Google Cloud Console orqali olinadi.

## Ishga tushirish

Terminalda loyiha papkasiga kiring va quyidagi buyruqni bering:

```bash
docker-compose up -d --build
```

### Muhim eslatma
Agar ma'lumotlar bazasi birinchi marta yaratilayotgan bo'lsa, migratsiyalarni amalga oshirish kerak bo'lishi mumkin. Hozircha `entrypoint.sh` da bu qator izohda turibdi.

## Tizimga kirish
- **Telegram Bot**: Botni oching va `/start` bosing.
- **Web Interface**: `http://localhost:8000` manzilida brauzer orqali kirasiz.
