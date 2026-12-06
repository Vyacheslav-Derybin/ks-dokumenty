# Статус деплоя КС-2/КС-3 — 07.12.2026

## Готово
- Код: https://github.com/Vyacheslav-Derybin/ks-dokumenty (публичное, main)
- Демо-версия (статическая, без API): https://clck.ru/3XUj6j и
  https://vyacheslav-derybin.github.io/ks-dokumenty-demo/
- Локально: http://127.0.0.1:8000 (FastAPI, полная версия)

## PythonAnywhere — состояние на момент паузы
- Аккаунт: vyacheslavvvv (залогинен на www.pythonanywhere.com)
- Токен API (рабочий, www): в `C:\tmp\ks_app\.env` → `PYTHONANYWHERE_TOKEN`
- Код уже на сервере: `/home/vyacheslavvvv/ks` (клон из GitHub)
- Виртуальное окружение создано: `/home/vyacheslavvvv/ks/venv` (Python 3.12, uvicorn, fastapi, jinja2)
- wsgi.py создан: `/home/vyacheslavvvv/ks/wsgi.py`
- Старое приложение удалено пользователем (домен освобождён)

## Что осталось сделать (завтра) — вручную в панели PythonAnywhere
Бесплатный план НЕ даёт создавать/менять webapps через API (ложная ошибка
`invalid_python_version` при POST). Поэтому создать приложение вручную:

1. https://www.pythonanywhere.com/user/vyacheslavvvv/webapps/ → «Add a new web app»
2. Домен `vyacheslavvvv.pythonanywhere.com`, «Manual configuration», Python 3.12
3. Заполнить:
   - Source code / Path: `/home/vyacheslavvvv/ks`
   - Virtualenv: `/home/vyacheslavvvv/ks/venv`
   - Command:
     `/home/vyacheslavvvv/ks/venv/bin/uvicorn --uds ${DOMAIN_SOCKET} --app-dir /home/vyacheslavvvv/ks/backend app.main:app`
4. Save → Reload
5. Проверить: https://vyacheslavvvv.pythonanywhere.com/health

## Альтернатива, если PythonAnywhere не устроит
- Render.com / Koyeb: бесплатно, нужна регистрация по email (можно помочь).
- Временный туннель из GitHub Actions (без регистрации, URL живёт ~6 ч).

## Безопасность
- Токен PythonAnywhere хранится только в `.env` (в .gitignore — не попадает в git).
- Репозиторий публичный, но секретов в нём нет.
