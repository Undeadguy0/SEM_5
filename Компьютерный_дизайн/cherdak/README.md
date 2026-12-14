# Чердак — адаптивные вайрфреймы (задание 6)

Сайт обмена вещами в общежитии. Десктоп 1920 и iPhone 14 (390 pt).

## Файлы

- `cherdak-wireframes.figcraft` — редактируемый файл. Открыть в FigCraft.
- `export/*.png` — по экрану
- `export/svg/*.svg` — то же вектором
- `export/board.png` — вся доска
- `build.py` — пересборка

## Сетка (как в методичке)

iPhone 14: 8 колонок, Stretch, margin 16, gutter 10, `#FF0000` 10%.

Desktop: 12 колонок, Stretch, margin 320, gutter 10, тот же цвет.

В файле сетка лежит дважды: layout grid фрейма (панель Layout grid) и слой `сетка …` поверх, чтобы она была видна на PNG. Слой залочен. Если мешает правкам — спрячь глазком.

## Экраны

Главная, объявления, карточка, форма «Сдать вещь», на телефоне ещё открытое меню.

Телефонные страницы выше 844 pt, чтобы влезла вся страница. Меню — точный iPhone 14, 390×844.

## Пересобрать

```bash
python3 build.py
figcraft-cli export cherdak-wireframes.figcraft --out export --format png
figcraft-cli export cherdak-wireframes.figcraft --out export/svg --format svg
```
