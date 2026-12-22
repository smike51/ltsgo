# history.ltsgo.ru — выкладка сайта (лендинг + карта)

Что: статичный сайт из `tools/build_site.py`: `/` — лендинг (`landing/`), `/map/` — карта (`proto/map`),
`/pisma/` и `/pallada/` — адреса книг (та же страница карты, книга берётся по `slug` из `map/data/index.json`). Где: starpom-app (45.43.166.101), `/opt/ltsgo/history`.
Контейнер `ltsgo-history` (caddy:2-alpine, file-server, без публичного порта, сеть `ai_network`, 64 МБ).

## 1. DNS (владелец)
Домен `ltsgo.ru` переводится на Cloudflare (NS у регистратора → NS Cloudflare).
В Cloudflare: `history` A → `45.43.166.101`, оранжевое облако (proxied), SSL/TLS = Full (strict).
До переезда запись указывала на 195.161.114.253 (хостинг Jino).

## 2. Файлы и контейнер (Релиз), из корня репозитория ltsgo
```sh
python -I -X utf8 tools/build_site.py   # собирает deploy/history/site (в git не идёт)
ssh starpom-app "rm -rf /opt/ltsgo/history/site.new && mkdir -p /opt/ltsgo/history/site.new"
scp deploy/history/docker-compose.yml starpom-app:/opt/ltsgo/history/
tar -C deploy/history/site -cf - . | ssh starpom-app "tar -C /opt/ltsgo/history/site.new -xf -"
ssh starpom-app "cd /opt/ltsgo/history && rm -rf site.old; [ -d site ] && mv site site.old; mv site.new site && docker compose up -d && docker compose restart"
ssh starpom-app "docker exec ltsgo-history wget -qO- http://localhost/ | head -c 80"
```
Повторная выкладка — те же шаги (старая версия остаётся в `site.old` для отката). `restart` обязателен:
контейнер держит старую папку, пока его не перезапустить.

## 3. Адрес в Caddy (Инфра, `/app/aurav/Caddyfile`)
```
history.ltsgo.ru {
	import cf_only
	encode gzip
	header {
		X-Content-Type-Options "nosniff"
		Referrer-Policy "strict-origin-when-cross-origin"
		-Server
		X-Robots-Tag "noindex, nofollow"
	}
	basic_auth {
		ltsgo <bcrypt-хеш>
	}
	reverse_proxy ltsgo-history:80
}
```
С 09.12.2026 сайт открыт: владелец решил снять пароль, Инфра убрала `basic_auth` из блока (старые логин и хеш —
`_private\ltsgo-history.txt`). `X-Robots-Tag noindex` снят для history.ltsgo.ru 09.12.2026 (слово владельца). `import cf_only` — сайт идёт через Cloudflare.

Сделано 19.11.2026: блок в Caddyfile («Инфра», бэкап `Caddyfile.pre-history-*`), сертификат LE получен.

## 3а. Форма связи
`docker-compose.yml`, `Caddyfile` (внутренний, в контейнере `ltsgo-history`) и `form/server.py` кладутся в `/opt/ltsgo/history/`
(`scp`), затем `docker compose up -d`. Сообщения — `/opt/ltsgo/history/form-data/messages.jsonl`. Почта включается файлом
`/opt/ltsgo/history/form.env` (только на сервере): `RESEND_API_KEY`, `MAIL_FROM`, `MAIL_TO`. Проверка: `GET /api/health` -> 200.

## 4. Проверка
https://history.ltsgo.ru/ — лендинг, карточки книг ведут на `/pallada/`, `/pisma/`, `/polo/` и `/odyssey/`;
https://history.ltsgo.ru/pallada/#goncharov-1852/20 — карта, остановка «Аньер (Анжер)», блок «Сегодня».
