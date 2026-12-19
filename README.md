<div align="center">

<img src="assets/logo.png" width="180" alt="Rob World Launcher"/>

# Rob World Launcher

**Кастомный лаунчер для Minecraft на Fabric — с авторским дизайном, автообновлениями и сервером Rob World.**

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-green)
![PyQt6](https://img.shields.io/badge/GUI-PyQt6-orange)
![Minecraft](https://img.shields.io/badge/Minecraft-1.21.x-brightgreen)
![Fabric](https://img.shields.io/badge/loader-Fabric-pink)
![License](https://img.shields.io/badge/license-proprietary-red)

</div>

---

## О проекте

**Rob World Launcher** — собственный лаунчер для игры на сервере Rob World.
Собственный клиент на Fabric, фирменный экран загрузки, автообновление прямо из репозитория и красивый интерфейс на PyQt6 — всё, чтобы зайти на сервер в один клик.

## Возможности

- **Запуск Minecraft в один клик** — Fabric-клиент с модами для сервера Rob World
- **Автообновление** — лаунчер сам проверяет версию на GitHub и предлагает обновиться
- **Проверка целостности** — при запуске сверяет файлы клиента с эталоном
- **Экран загрузки** — фирменный оверлей с логотипом и прогрессом
- **Настройки** — объём оперативной памяти, пути к игре и лаунчеру, автообновление, частота опроса, удаление лаунчера
- **Страница новостей** — обновления сервера прямо в лаунчере
- **Скруглённый интерфейс** — резкий фон, градиентный сайдбар, анимации
- **Установщик** — отдельный установщик с красивым фоном и скруглёнными углами

## Скриншоты

| Лаунчер | Настройки |
| :---: | :---: |
| ![Главный экран](assets/screenshots/main.png) | ![Настройки](assets/screenshots/settings.png) |

## Установка

1. Скачай последний релиз со страницы [Releases](../../releases)
2. Запусти `RobWorldSetup.exe`
3. Готово — запускай лаунчер и играй

## Сборка из исходников

```bash
git clone https://github.com/Brukill1/robworld-launcher.git
cd robworld-launcher

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
python main.py
```

Сборка exe-файла:

```bash
pyinstaller --clean --onefile --windowed --icon=icon.ico launcher.spec
```

## Структура проекта

```
robworld-launcher/
├── main.py               # Точка входа лаунчера
├── launcher/
│   ├── ui.py             # Интерфейс (PyQt6)
│   ├── updater.py        # Проверка и установка обновлений
│   └── settings.py       # Пользовательские настройки
├── clientpack/           # Клиент Minecraft для доставки игрокам
│   └── mods/             # Fabric-моды
├── installer/            # Установщик
└── assets/               # Логотипы, фоны, скриншоты
```

## Roadmap

- [x] Автообновление лаунчера
- [x] Проверка целостности клиента
- [x] Настройки с прокруткой
- [x] Установщик
- [ ] Онлайн-мониторинг сервера
- [ ] Мультиязычность

## Разработка

Проект развивается командой Rob World. Если нашёл баг — создай [Issue](../../issues) с описанием, шагами воспроизведения и логом из «Журнала» в лаунчере.

<div align="center">

**Rob World** — полиция против грабителей. Не даётся никому.

</div>
