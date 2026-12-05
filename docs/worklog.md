# Worklog — TSIS #01, personal website

Журнал работы: что сделано, какие решения приняты и почему, какие баги найдены и исправлены.

## 2026-12-06

### 1. Инициализация
- `git init` (ветка `main`). Исходное ТЗ перенесено из корня в `docs/initial-prompt.md` без изменений.
- Созданы `docs/.gitkeep` (по ТЗ) и этот журнал.

### 2. Уточнения по ТЗ (заданы автору до начала работы)
- **Стек проектов в ТЗ не указан**, а карточки должны его показывать. Решение автора: взять стек из публичных репозиториев github.com/Sanzhar872.
  - Auto Razbor Zhomart (`AutoRazbor-Zhomart`): frontend `package.json` — Next.js 14, React, TypeScript, Tailwind CSS; backend `requirements.txt` — Flask, SQLAlchemy, PostgreSQL (psycopg2).
  - Autoparts Sales Tracker (`autoparts-sales-tracker`): README — React + Vite + TypeScript, FastAPI, SQLAlchemy, PostgreSQL (Supabase), openpyxl.
  - Cinema Web: репозитория в аккаунте нет (командный проект, вероятно, у сокомандника) → строка «Стек» у карточки **не выводится**, чтобы ничего не выдумывать. Требует проверки автором.
- **Внеучебная деятельность (FR-06)** в ТЗ не описана. Решение автора: описать личные проекты вне учёбы и развитие онлайн-продаж авторазбора — только факты из ТЗ.
- **Навыки** в ТЗ не перечислены, но страница about должна их содержать. Список собран из языков и зависимостей тех же репозиториев (Python, TypeScript, Java, React, Next.js, FastAPI, Flask, PostgreSQL, Docker и т. д.) — помечено «к проверке».
