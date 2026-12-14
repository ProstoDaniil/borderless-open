# Borderless Open

Утилита для Windows: делает окно игры безрамочным на весь экран и умеет запускать игры с ограничением по ядрам CPU и приоритетом процесса.

A Windows utility: turns a game window into borderless fullscreen, and can launch games with a CPU affinity limit and process priority.

Содержание: Русский · English

Готовая сборка: [Releases](https://github.com/ProstoDaniil/borderless-open/releases/latest)


![Borderless Open](main.png)

---

## Русский

### Что это

Borderless Open — лёгкая утилита (один файл Python), которая решает две задачи:

1. **Безрамочное окно.** Игра в оконном режиме растягивается на весь монитор без рамки, Alt+Tab мгновенный, переключение приложений не виснет.
2. **Ядра и приоритет.** Ярлык запускает игру и сразу выставляет ей маску ядер CPU и приоритет процесса — полезно старым движкам, которые плохо переносят много потоков.

### Возможности

- Глобальная горячая клавиша (`Shift+Home` по умолчанию) — снять рамку с активного окна, повторное нажатие возвращает рамку.
- Выбор монитора: растягивать на тот, где окно, или всегда на заданный.
- Ярлык игры на рабочем столе: запуск + маска ядер + приоритет.
- Опция «без HT» (одно логическое ядро на физическое) для движков, страдающих от SMT/HT.
- Профиль на игру: монитор, ядра, приоритет, «дожимать рамку».
- «Дожимание»: если игра возвращает рамку после Alt+Tab или смены разрешения — снимется снова.
- Иконка в трее, автозапуск с Windows, звук и всплывающее уведомление при срабатывании.
- Интерфейс на русском и английском (переключатель RU / EN).
- Настройки и журнал в `%APPDATA%\BorderlessOpen\`.

### Требования

- Windows 10 / 11
- Python 3.9+
- `customtkinter` (интерфейс), опционально `pystray` + `Pillow` (иконка в трее)

### Установка

    git clone https://github.com/ProstoDaniil/borderless-open.git
    cd borderless-open
    pip install -r requirements.txt
    python borderless_open.py

Файл `requirements.txt`:

    customtkinter
    pystray
    Pillow

Без `pystray` / `Pillow` программа тоже работает — просто без значка в трее.

### Быстрый старт

1. Запусти `borderless_open.py`.
2. Запусти игру, переведи её в **оконный** режим (`Alt+Enter`).
3. Переключись на игру и нажми **`Shift+Home`** — окно растянется на весь экран без рамки.
4. Ещё раз `Shift+Home` — рамка вернётся.

> Из эксклюзивного полноэкранного режима растягивание не работает: сначала нужен оконный режим. Это ограничение Direct3D, а не программы.

### Горячая клавиша

- По умолчанию `Shift+Home`. Меняется в поле «Горячая клавиша», формат: `ctrl+alt+f12`, `shift+home`, `alt+enter` и т.п.
- Хоткей работает глобально, пока программа запущена; окно можно свернуть в трей.
- Клавиша применяется к окну, которое сейчас в фокусе.

### Ярлыки и ядра CPU

Вкладка «Ярлыки»:

- **`+ добавить игру`** — выбрать `.exe`; на рабочем столе появится ярлык `<Игра> (borderless).lnk`.
- **`⚙`** — настройки этой игры:
  - **Процесс игры** — настоящий `.exe` игры, если выбранный файл является лаунчером.
  - **Ядра процессора** — `все ядра`, `без HT — N физ.`, `N ядер`.
  - **Приоритет** — обычный / выше / высокий.
- **`↻`** — пересоздать ярлык, **`✕`** — удалить игру и ярлык.

Ярлык делает только две вещи: запускает игру (через `steam://rungameid` для Steam-игр) и выставляет ядра + приоритет найденному процессу игры, повторяя маску каждые 20 секунд, пока процесс жив. Окно он не трогает — растягивание остаётся за хоткеем.

Если exe — лаунчер, процесс игры ищется:

1. по указанному «Процессу игры»,
2. по любому процессу, запущенному из папки лаунчера.

### Настройки

- **Дожимать рамку** — автоматически возвращать безрамочный режим, если окно его потеряло.
- **Звук + тост** — короткий системный звук и уведомление при срабатывании хоткея.
- **Сворачивать в трей** — окно прячется в трей (нужен `pystray`), хоткей продолжает работать.
- **Запускать вместе с Windows** — запись в `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- **Монитор для хоткея** — `авто` (растянуть на монитор окна) или конкретный монитор.
- **Открыть папку данных** — открывает `%APPDATA%\BorderlessOpen\`.

### Где хранятся данные

| Файл | Путь |
|---|---|
| Настройки | `%APPDATA%\BorderlessOpen\borderless_open.json` |
| Журнал | `%APPDATA%\BorderlessOpen\borderless_log.txt` |

При первом запуске старой версии файлы из папки с программой переносятся туда автоматически. В журнале видно каждое действие: запуск игры, найденный процесс, применённые ядра и приоритет, количество потоков.

### Сборка в exe

    pip install pyinstaller
    pyinstaller --noconfirm --onedir --windowed --name "Borderless Open" borderless_open.py

Рекомендуется `--onedir`. С `--onefile` PyInstaller при выходе иногда показывает предупреждение `Failed to remove temporary directory` — это его поведение, не ошибка программы.

### Известные ограничения

- Не работает из эксклюзивного полноэкранного режима — нужен оконный (`Alt+Enter`).
- Windows открывает эксклюзивный фуллскрин на основном мониторе; чтобы игра оказалась на другом, выбери монитор в настройках и примени хоткей.
- Не меняет разрешение и частоту обновления монитора — только размер и рамку окна.
- OLED-пресеты (Premium Color и т.п.) не переключаются: это настройки самого монитора, не ОС.

---

## English

### What it is

Borderless Open is a lightweight Windows utility (a single Python file) that does two jobs:

1. **Borderless window.** A game running windowed is stretched to the full monitor without a frame, so Alt+Tab is instant and switching apps never hangs.
2. **Cores and priority.** A shortcut launches the game and immediately applies a CPU affinity mask and process priority — useful for old engines that handle many threads badly.

### Features

- Global hotkey (`Shift+Home` by default): strip the frame from the active window, press again to restore it.
- Monitor choice: stretch onto the window's monitor or always onto a chosen one.
- Desktop shortcut per game: launch + affinity mask + priority.
- “No HT” option (one logical core per physical core) for engines that suffer from SMT/HT.
- Per-game profile: monitor, cores, priority, “keep re-applying”.
- “Keep re-applying”: if the game restores its frame after Alt+Tab or a resolution change, it is stripped again.
- Tray icon, start with Windows, sound and toast notification on action.
- Russian and English UI (RU / EN switch).
- Settings and log in `%APPDATA%\BorderlessOpen\`.

### Requirements

- Windows 10 / 11
- Python 3.9+
- `customtkinter` (UI), optional `pystray` + `Pillow` (tray icon)

### Installation

    git clone https://github.com/ProstoDaniil/borderless-open.git
    cd borderless-open
    pip install -r requirements.txt
    python borderless_open.py

The `requirements.txt` file:

    customtkinter
    pystray
    Pillow

Without `pystray` / `Pillow` the app still works — just without a tray icon.

### Quick start

1. Run `borderless_open.py`.
2. Launch the game and switch it to **windowed** mode (`Alt+Enter`).
3. Focus the game and press **`Shift+Home`** — the window is stretched fullscreen without a frame.
4. Press `Shift+Home` again to bring the frame back.

> Stretching does not work from exclusive fullscreen: switch to windowed first. That is a Direct3D limitation, not the app's.

### Hotkey

- Default `Shift+Home`. Editable in the “Hotkey” field; format: `ctrl+alt+f12`, `shift+home`, `alt+enter`, etc.
- Works globally while the app is running; the window can be minimized to tray.
- Applies to the currently focused window.

### Shortcuts and CPU affinity

“Shortcuts” tab:

- **`+ add game`** — pick an `.exe`; a desktop shortcut `<Game> (borderless).lnk` is created.
- **`⚙`** — per-game settings:
  - **Game process** — the real game `.exe` if the chosen file is a launcher.
  - **CPU cores** — `all cores`, `no HT — N phys.`, `N cores`.
  - **Priority** — normal / above normal / high.
- **`↻`** — recreate the shortcut, **`✕`** — remove the game and its shortcut.

The shortcut does only two things: launches the game (via `steam://rungameid` for Steam games) and applies affinity + priority to the found game process, re-applying the mask every 20 seconds while the process is alive. It never touches windows — stretching stays on the hotkey.

If the exe is a launcher, the game process is found by:

1. the configured “Game process”,
2. any process running from the launcher's folder.

### Settings

- **Re-apply frame** — automatically restore borderless mode if the window loses it.
- **Sound + toast** — short system beep and notification when the hotkey fires.
- **Minimize to tray** — hide the window to tray (requires `pystray`); the hotkey keeps working.
- **Start with Windows** — writes to `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- **Hotkey monitor** — `auto` (use the window's monitor) or a specific monitor.
- **Open data folder** — opens `%APPDATA%\BorderlessOpen\`.

### Where data is stored

| File | Path |
|---|---|
| Settings | `%APPDATA%\BorderlessOpen\borderless_open.json` |
| Log | `%APPDATA%\BorderlessOpen\borderless_log.txt` |

On first launch of an older version, files next to the executable are moved there automatically. The log records every action: game launch, found process, applied cores and priority, thread count.

### Building an exe

    pip install pyinstaller
    pyinstaller --noconfirm --onedir --windowed --name "Borderless Open" borderless_open.py

`--onedir` is recommended. With `--onefile`, PyInstaller sometimes shows `Failed to remove temporary directory` on exit — that is PyInstaller's behaviour, not an app error.

### Known limitations

- Does not work from exclusive fullscreen — windowed mode is required (`Alt+Enter`).
- Windows opens exclusive fullscreen on the primary monitor; to have the game on another display, pick that monitor in settings and apply the hotkey.
- Does not change resolution or refresh rate — only window size and frame.
- Monitor OSD presets (Premium Color etc.) are not switched: those live on the monitor, not in Windows.

---

## License / Лицензия

MIT
