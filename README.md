# Sanzhar Saparkhan — personal website

Личный сайт-визитка Санжара Сапархана, студента KBTU (School of Information Technology and Engineering, «Информационные системы»). Учебный проект TSIS #01 по Software Engineering.

- Три языка: қазақша / русский / English (по умолчанию — русский).
- Чистый HTML5 + CSS3 + vanilla JavaScript: без фреймворков, npm, сборщиков и CDN.
- Светлая и тёмная тема (`prefers-color-scheme`), анимации с учётом `prefers-reduced-motion`.
- Хостинг: InfinityFree (Apache).

## Ссылки

| Что | Ссылка |
|---|---|
| Сайт | _добавить после деплоя на InfinityFree_ |
| GitHub | https://github.com/Sanzhar872 |
| LinkedIn | https://www.linkedin.com/in/%D1%81%D0%B0%D0%BD%D0%B6%D0%B0%D1%80-%D1%81%D0%B0%D0%BF%D0%B0%D1%80%D1%85%D0%B0%D0%BD-70a88b353/ |
| Auto Razbor Zhomart | https://auto-razbor-zhomart.vercel.app |
| Autoparts Sales Tracker | https://autoparts-sales-tracker.vercel.app |
| Cinema Web (командный) | https://cinema-web-zeta.vercel.app |

## Структура

```
/
├── index.html          Главная: имя, представление, «Чем горжусь», планы
├── education.html      KBTU, специальность, школа, изученные предметы
├── projects.html       Проекты (карточки) и опыт работы на авторазборе
├── about.html          Интересы, навыки, языки, внеучебная деятельность
├── contact.html        GitHub, LinkedIn, заявление о приватности
├── 404.html            Страница ошибки (пути от корня: /assets/…)
├── .htaccess           HTTPS-редирект, ErrorDocument 404, заголовки безопасности
├── assets/
│   ├── css/style.css   Все стили, CSS-переменные в :root
│   ├── js/main.js      Бургер-меню, анимации появления
│   ├── js/i18n.js      Логика переключения языка
│   ├── js/i18n/        Словари kk.js, ru.js, en.js
│   └── img/            favicon.svg (сюда же — будущее фото)
├── tools/check-i18n.js Проверка словарей и ключей в HTML/JS
├── tools/build_report.py Сборка docs/01_Report.docx
├── tests/              E2E-тесты и скриншоты задеплоенного сайта (Playwright)
├── docs/               Исходное ТЗ, журнал работы, позже — UML и отчёт
├── README.md
├── AGENTS.md           Инструкции для AI-агентов и критерии приёмки
└── LICENSE             MIT
```

## Локальный запуск

Сборка не нужна. Есть два варианта:

1. **Просто открыть `index.html`** двойным щелчком. Работает всё, кроме `404.html`: в ней пути от корня сайта (`/assets/...`), чтобы она корректно открывалась на любом URL сервера.
2. **Локальный сервер** (ближе к хостингу):
   ```bash
   python -m http.server 8080
   ```
   Затем открыть http://localhost:8080.

Проверка словарей (нужен Node.js, без зависимостей):

```bash
node tools/check-i18n.js
```

## Автотесты (задеплоенный сайт)

`tests/e2e.py` — 18 приёмочных тестов по AC-01…AC-08 и NFR (Playwright + axe-core + Lighthouse). `tests/screenshots.py` — 36 скриншотов (6 страниц × kk/ru/en × 1440/375 px). Сайту эти инструменты не нужны, на хостинг они не загружаются.

```bash
pip install playwright && python -m playwright install chromium
npm install axe-core lighthouse          # в любой временной папке
AXE_JS=<путь>/axe-core/axe.min.js LIGHTHOUSE=<путь>/.bin/lighthouse python tests/e2e.py [base_url]
python tests/screenshots.py [base_url]
```

- По умолчанию `base_url` = https://sanzhar-saparkhan.infinityfree.io.
- T10–T12 (404, редирект HTTP→HTTPS, заголовки) требуют Apache с `.htaccess`, поэтому на локальном `python -m http.server` они падают.
- Без `AXE_JS`/`LIGHTHOUSE` тесты T15, T16, T18 помечаются как SKIPPED, а не PASS.
- Результаты сохраняются в `tests/results/` (JSON + Markdown).
- curl не подходит: InfinityFree отдаёт JS-проверку от ботов (`?i=1`).

## Деплой на InfinityFree

1. Создать аккаунт и сайт на InfinityFree и выбрать бесплатный поддомен.
2. В панели включить бесплатный SSL-сертификат и дождаться, пока он заработает. Пока HTTPS не готов, редирект из `.htaccess` будет вести на неработающий адрес.
3. Открыть **File Manager** (или подключиться по FTP, например через FileZilla) и перейти в папку `htdocs`.
4. Удалить из `htdocs` стандартный `index2.html` / `default.php`, если он есть.
5. Загрузить в `htdocs` **содержимое** проекта: `index.html`, `education.html`, `projects.html`, `about.html`, `contact.html`, `404.html`, `.htaccess` и папку `assets/`. Папки `docs/`, `tools/`, `tests/`, `.git/`, `.claude/` и файлы `*.md` загружать не нужно. Если они всё же попадут на сервер, `.htaccess` отдаст на них 403: запрещены dot-файлы `.git*` и `.claude`, папки `tools/`, `docs/`, `tests/` и расширения `md`, `py`, `zip`, `mmd`, `json`, `docx`, `pdf` (проверяется тестом T19). `.txt` не запрещён, чтобы `/robots.txt` оставался обычной 404.
6. Проверить: `http://…` перенаправляет на `https://…`, несуществующий адрес показывает нашу 404, переключатель языков работает.

> InfinityFree при первом визите может показать проверку браузера с технической cookie `__test`. Это механизм хостинга, а не сайта; он упомянут в privacy statement.

## Как добавить или изменить текст

Все тексты лежат в трёх словарях: `assets/js/i18n/kk.js`, `ru.js`, `en.js`. Набор ключей в них должен совпадать.

1. Придумать ключ по схеме `раздел.подраздел.имя`, например `about.extra.hackathon`.
2. Добавить его **во все три** словаря.
3. В HTML добавить элемент с атрибутом `data-i18n` и русским текстом как fallback:
   ```html
   <li data-i18n="about.extra.hackathon">Русский текст из ru.js</li>
   ```
   Для атрибутов (`alt`, `aria-label`, `title`, `content`):
   ```html
   <img src="assets/img/photo.jpg" alt="Фото" data-i18n-attr="alt:common.photoAlt">
   ```
4. Запустить `node tools/check-i18n.js`. Скрипт проверит, что ключи совпадают, значения не пустые, все ключи из HTML есть в словарях, а русский fallback совпадает с `ru.js`.

Элемент с `data-i18n` должен содержать только текст: при смене языка его содержимое целиком заменяется через `textContent`.

## Как заменить фото

Фото лежит в `assets/img/Sanzhik.jpg` и подключено в `index.html` как `<img class="avatar" … width="355" height="474">`. Чтобы заменить его, положите новый файл и поправьте `src`, `width` и `height` (реальные размеры картинки — так нет сдвига вёрстки). Портрет обрезается в круг через `object-fit: cover`, лицо держится за счёт `object-position: 50% 30%`. Желательно взять JPEG или WebP весом до 100 KB. Имя файла на хостинге чувствительно к регистру.

## Внешние ресурсы и лицензии

| Ресурс | Где используется | Лицензия |
|---|---|---|
| Системные шрифты ОС (`system-ui`, Segoe UI, Roboto, SF Pro и т. д.) | типографика | шрифты установлены на устройстве посетителя; сайт их не распространяет |
| Иконки и favicon | нарисованы вручную (CSS и SVG) | MIT, как и весь проект |

Внешних библиотек, CDN, веб-шрифтов, аналитики и трекеров нет.

## Лицензия

Код распространяется по лицензии [MIT](LICENSE). Тексты о биографии автора принадлежат автору.
