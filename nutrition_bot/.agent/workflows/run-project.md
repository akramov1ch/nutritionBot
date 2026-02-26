---
description: Loyihani Docker orqali ishga tushirish
---

# Proyektni ishga tushirish (Run Project)

Ushbu workflow loyihani Docker konteynerlarida ishga tushiradi.

1. `.env` va `google_creds.json` fayllari mavjudligini tekshiring.
2. Quyidagi buyruqni terminalda ishga tushiring:

// turbo
```powershell
docker-compose up -d --build
```

3. Konteynerlar holatini tekshirish:
```powershell
docker-compose ps
```

4. Bot va API loglarini ko'rish:
```powershell
docker-compose logs -f bot
```
