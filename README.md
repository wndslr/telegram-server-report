# tgServerReport

Телеграм-бот на aiogram, который следит за состоянием сервера (CPU, RAM, диск, uptime):
присылает плановые отчёты по расписанию и мгновенные алерты при превышении порогов нагрузки,
а также уведомляет, когда метрика возвращается в норму.

## Что умеет

- Отправлять плановый отчёт о состоянии сервера раз в `REPORT_INTERVAL` секунд.
- Слать отчет по запросу командаой `/status`.
- Присылает alert при превышении порога по CPU / RAM / диску.
- Повторно напоминает, если проблема не уходит дольше `ALERT_COOLDOWN`.
- Шлет уведомление "восстановлено", когда метрика падает обратно ниже порога.

## Требования

- Python 3.10+ (для запуска без Docker) либо Docker + Docker Compose (для запуска в контейнере)
- Telegram-бот, созданный через [@BotFather](https://t.me/BotFather)
- Виртуальная машина в Yandex Cloud (или любой Linux-сервер)

Есть два способа запустить бота на сервере

- systemd (бот работает напрямую в системе)
- Docker (бот работает в контейнере).

Шаги 1-4 общие для обоих способов, дальше небходимо выбрать нужный раздел.

## Деплой на виртуалку в Yandex Cloud (Для примера)

### 1. Создать виртуальную машину

В Yandex Cloud создаем VMку**.

- Образ: Ubuntu 22.04 LTS
- Платформа: Intel Ice Lake (или любая по умолчанию)
- Конфигурация: минимальной достаточно (2 vCPU, 20% performance, 2 GB RAM)
- Диск: 10 GB хватит с запасом
- Сеть: публичный IP включить (нужен для SSH и обновлений пакетов)
- SSH-ключ: прикрепить свой публичный ключ при создании ВМ (Создать у себя на хост-машине)

Либо то же самое через CLI:

```bash
yc compute instance create \
  --name tg-server-report \
  --zone ru-central1-a \
  --network-interface subnet-name=default-ru-central1-a,nat-ip-version=ipv4 \
  --create-boot-disk image-family=ubuntu-2204-lts,size=20 \
  --cores=2 --memory=2GB --core-fraction=20 \
  --ssh-key ~/.ssh/id_rsa.pub
```

После создания скопируйте внешний IP VM, он понадобится для подключения.

### 2. Подключиться по SSH

```bash
ssh ваш_user@<внешний_IP_ВМ>
```

### 3. Установить системные зависимости

Для способа через systemd:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip git
```

Для способа через Docker:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git docker.io docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

После `usermod` **важно** переподключиться по SSH, чтобы `docker` работал без `sudo`.

### 4. Скопировать проект на сервер

Самый простой и быстрый способ клонировать логику бота через git:

```bash
sudo apt install -y git
git clone https://github.com/wndslr/telegram-server-report ~/tgServerReport
cd ~/tgServerReport
```

Можно передать архив проекта напрямую с локальной машины через `scp`, скачав .zip репозитория
(команда выполняется хосте, не на сервере):

```bash
scp tgServerReport.zip ваш_user@<внешний_IP_ВМ>:~/
```

Затем на сервере:

```bash
sudo apt install -y unzip
unzip tgServerReport.zip -d ~/tgServerReport
cd ~/tgServerReport
```

### 5. Настроить `.env`

Общий шаг для обоих способов. Скопировать пример и заполнить своими значениями:

```bash
cp .env.example .env
nano .env
```

Что нужно заполнить:

```
BOT_TOKEN = токен, который выдал @BotFather
CHAT_ID = ваш числовой id (узнать можно у @userinfobot)

REPORT_INTERVAL=3600 # период плановых отчётов, сек
CHECK_INTERVAL=60 # период проверки порогов, сек
CPU_THRESHOLD=90 # порог CPU, %
RAM_THRESHOLD=90 # порог RAM, %
DISK_THRESHOLD=90 # порог диска, %
ALERT_COOLDOWN=1800 # минимальный интервал между повторными алертами, сек

DISK_PATH=/ # для Docker поставить /hostfs, объяснение ниже
```

---

## Вариант А: запуск через systemd

### Создать виртуальное окружение и установить зависимости

```bash
cd ~/tgServerReport
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Проверить, что бот запускается

```bash
python main.py
```

Если всё настроено верно, в логе не будет ошибок, а команда `/status` в Telegram
должна вернуть текущее состояние сервера. Остановить `Ctrl+C`.

### Запустить бота как системную службу

Чтобы бот работал постоянно и перезапускался сам при падении или перезагрузке сервера,
нужно создать systemd-сервис.

```bash
sudo nano /etc/systemd/system/tg-server-report.service
```

Содержимое (путь подставить свой, если домашняя директория не `/home/ubuntu`):

```ini
[Unit]
Description=Telegram server report bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/tgServerReport
ExecStart=/home/ubuntu/tgServerReport/.venv/bin/python main.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Включить и запустить:

```bash
sudo systemctl daemon-reload
sudo systemctl enable tg-server-report
sudo systemctl start tg-server-report
```

### 9А. Проверить статус и логи службы

```bash
sudo systemctl status tg-server-report
journalctl -u tg-server-report -f
```

Флаг `-f` показывает лог в реальном времени, чтобы сразу увидеть,
приходят ли плановые отчёты и alert.

---

## Вариант Б: запуск через Docker

### Важный нюанс

Бот следит за ресурсами **хоста**, а не контейнера, поэтому `docker-compose.yml`
пробрасывает внутрь хостовые `/proc`, `/sys` и корневой диск, а `pid: host` даёт
контейнеру видеть процессы хоста. Без этого CPU/RAM/диск показывали бы данные
самого контейнера, а не сервера.

### Указать правильный `DISK_PATH`

В `.env` написать:

```
DISK_PATH=/hostfs
```

Это путь, по которому хостовый диск будет виден внутри контейнера
(см. volume `/:/hostfs:ro` в `docker-compose.yml`).

### Собрать и запустить контейнер

```bash
docker compose up -d --build
```

Флаг `-d` запускает контейнер в фоне, `--build` пересобирает образ из `Dockerfile`.

### 8Б. Проверить, что бот работает

```bash
docker compose ps
docker compose logs -f
```

`logs -f` это вывод логов в реальном времени, аналог `journalctl -f` из варианта с systemd.
Команда `/status` в Telegram должна вернуть текущее состояние сервера.

### Обновление (Docker)

### Остановка

```bash
docker compose down
```

---

## Структура проекта

```
tgServerReport/
├── main.py # точка входа: создаёт бота и запускает задачи
├── config.py # чтение и валидация .env
├── metrics.py # сбор метрик (CPU, RAM, диск, uptime)
├── alerts.py # логика порогов, алертов и восстановления
├── handlers.py # команды бота (/status) и фоновые задачи
├── requirements.txt # зависимости
├── Dockerfile # сборка образа бота
├── docker-compose.yml # запуск в контейнере с доступом к метрикам хоста
├── .dockerignore
├── .env.example # шаблон переменных окружения
├── .gitignore
└── README.md
```
