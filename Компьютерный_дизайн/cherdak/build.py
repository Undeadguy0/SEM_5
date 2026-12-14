#!/usr/bin/env python3
"""Чердак — адаптивные вайрфреймы (задание 6). Генерирует .figcraft через figcraft-cli run."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "cherdak.script.json"
OUT = ROOT / "cherdak-wireframes.figcraft"

INK = "#1A1A1A"
MUTED = "#6B6B6B"
LINE = "#1A1A1A"
IMG = "#D4D4D4"
CHIP = "#EFEFEF"
SOFT = "#F5F5F5"
WHITE = "#FFFFFF"
GRID = "#FF00001A"
FONT = "Inter"

PHONE_W = 390
DESK_W = 1920
DESK_M = 320
DESK_GUTTER = 10
DESK_COLS = 12
PHONE_GRID = {
    "kind": "columns",
    "count": 8,
    "gutter": 10,
    "offset": 16,
    "align": "stretch",
    "color": GRID,
}
DESK_GRID = {
    "kind": "columns",
    "count": DESK_COLS,
    "gutter": DESK_GUTTER,
    "offset": DESK_M,
    "align": "stretch",
    "color": GRID,
}


class Doc:
    def __init__(self):
        self.cmds: list[dict] = []
        self.n = 2

    def create(self, **params) -> int:
        params.setdefault("select", False)
        self.cmds.append({"command": "node.create", "params": params})
        nid = self.n
        self.n += 1
        return nid

    def set(self, ids, **props) -> None:
        if isinstance(ids, int):
            ids = [ids]
        self.cmds.append({"command": "node.set", "params": {"ids": ids, "props": props}})

    def grid(self, nid: int, grid: dict) -> None:
        self.cmds.append({"command": "grid.add", "params": {"ids": [nid], "grid": grid}})

    def frame(self, parent, x, y, w, h, name, fills=None, stroke=True, **props) -> int:
        p = {
            "fills": fills if fills is not None else [WHITE],
            "strokeAlign": "inside",
            **props,
        }
        if stroke:
            p.setdefault("strokes", [LINE])
            p.setdefault("strokeWeight", 1)
        else:
            p.setdefault("fills", fills if fills is not None else [WHITE])
            p["strokes"] = []
            p["strokeWeight"] = 0
        kw = {
            "type": "frame",
            "name": name,
            "x": x,
            "y": y,
            "width": w,
            "height": h,
            "props": p,
        }
        if parent is not None:
            kw["parent"] = parent
        return self.create(**kw)

    def rect(self, parent, x, y, w, h, name="rect", fill=None, **props) -> int:
        p = {"fills": [fill or IMG], **props}
        return self.create(
            type="rectangle",
            parent=parent,
            x=x,
            y=y,
            width=w,
            height=h,
            name=name,
            props=p,
        )

    def txt(
        self,
        parent,
        text,
        x,
        y,
        *,
        w=None,
        size=14,
        style="Regular",
        color=INK,
        align="left",
        name=None,
    ) -> int:
        props = {
            "fontFamily": FONT,
            "fontStyle": style,
            "fontSize": size,
            "fills": [color],
            "textAlign": align,
        }
        kw = {
            "type": "text",
            "parent": parent,
            "x": x,
            "y": y,
            "text": text,
            "name": name or text[:48],
            "props": props,
        }
        if w is not None:
            kw["width"] = w
            props["textAutoResize"] = "height"
        return self.create(**kw)

    def photo(self, parent, x, y, w, h, name="фото") -> int:
        f = self.frame(
            parent, x, y, w, h, name, fills=[IMG], clip=True, cornerRadius=4
        )
        self.create(
            type="vector",
            parent=f,
            x=0,
            y=0,
            path=f"M0 0 L{w} {h}",
            name="x1",
            props={"fills": [], "strokes": ["#9A9A9A"], "strokeWeight": 1},
        )
        self.create(
            type="vector",
            parent=f,
            x=0,
            y=0,
            path=f"M{w} 0 L0 {h}",
            name="x2",
            props={"fills": [], "strokes": ["#9A9A9A"], "strokeWeight": 1},
        )
        return f

    def btn(self, parent, label, x, y, w, h=40, filled=True, name=None) -> int:
        f = self.frame(
            parent,
            x,
            y,
            w,
            h,
            name or label,
            fills=[INK if filled else WHITE],
            cornerRadius=6,
        )
        self.txt(
            f,
            label,
            0,
            (h - 16) / 2,
            w=w,
            size=13,
            style="Medium",
            color=WHITE if filled else INK,
            align="center",
        )
        return f

    def chip(self, parent, label, x, y, w=108, h=32) -> int:
        f = self.frame(parent, x, y, w, h, label, fills=[CHIP], cornerRadius=16)
        self.txt(f, label, 0, 8, w=w, size=12, style="Medium", align="center")
        return f

    def field(self, parent, label, placeholder, x, y, w, h=72) -> int:
        g = self.frame(parent, x, y, w, h, label, fills=[], stroke=False)
        self.txt(g, label, 0, 0, w=w, size=12, style="Medium", color=MUTED)
        box_h = max(44, h - 28)
        box = self.frame(g, 0, 22, w, box_h, "input", fills=[WHITE], cornerRadius=6)
        self.txt(box, placeholder, 12, 13, w=w - 24, size=13, color=MUTED)
        return g

    def paint_phone_grid(self, parent, h: float) -> int:
        overlay = self.frame(
            parent, 0, 0, PHONE_W, h, "сетка 8 col · 16/10", fills=[], stroke=False
        )
        self.set(overlay, locked=True)
        col = (PHONE_W - 32 - 70) / 8
        x = 16.0
        for i in range(8):
            self.rect(overlay, x, 0, col, h, f"col {i + 1}", fill=GRID)
            x += col + 10
        return overlay

    def paint_desk_grid(self, parent, w: float, h: float) -> int:
        overlay = self.frame(
            parent, 0, 0, w, h, "сетка 12 col · 320/10", fills=[], stroke=False
        )
        self.set(overlay, locked=True)
        col = (w - 2 * DESK_M - (DESK_COLS - 1) * DESK_GUTTER) / DESK_COLS
        x = float(DESK_M)
        for i in range(DESK_COLS):
            self.rect(overlay, x, 0, col, h, f"col {i + 1}", fill=GRID)
            x += col + DESK_GUTTER
        return overlay

    def burger(self, parent, x, y) -> int:
        f = self.frame(parent, x, y, 24, 24, "меню", fills=[], stroke=False)
        for i, yy in enumerate((4, 11, 18)):
            self.rect(f, 3, yy, 18, 2, f"bar{i}", fill=INK, cornerRadius=1)
        return f

    def close_icon(self, parent, x, y) -> int:
        f = self.frame(parent, x, y, 24, 24, "закрыть", fills=[], stroke=False)
        self.create(
            type="vector",
            parent=f,
            x=5,
            y=5,
            path="M0 0 L14 14 M14 0 L0 14",
            name="x",
            props={"fills": [], "strokes": [INK], "strokeWeight": 1.5},
        )
        return f


def listing_card(d: Doc, parent, x, y, w, title, price, meta, img_h) -> int:
    h = img_h + 88
    card = d.frame(parent, x, y, w, h, title, fills=[WHITE], cornerRadius=8)
    d.photo(card, 0, 0, w, img_h, "фото")
    d.txt(card, title, 12, img_h + 10, w=w - 24, size=14, style="SemiBold")
    d.txt(card, price, 12, img_h + 34, w=w / 2 - 12, size=14, style="Medium")
    d.txt(card, meta, w / 2, img_h + 34, w=w / 2 - 12, size=12, color=MUTED, align="right")
    d.txt(card, "вчера · 3 отклика", 12, img_h + 56, w=w - 24, size=11, color=MUTED)
    return card


def label(d: Doc, x, y, w, text) -> int:
    return d.txt(None, text, x, y, w=w, size=13, style="Medium", color=MUTED, name=f"label {text}")


def header_desk(d: Doc, parent, w) -> int:
    m = DESK_M
    h = d.frame(parent, 0, 0, w, 72, "шапка", fills=[WHITE])
    d.rect(h, 0, 71, w, 1, "rule", fill=LINE)
    d.txt(h, "ЧЕРДАК", m, 24, size=18, style="Bold")
    nav_x = m + 150
    for t in ("Объявления", "Категории", "Как это работает"):
        d.txt(h, t, nav_x, 28, size=13, style="Medium")
        nav_x += 150
    search = d.frame(h, w - m - 360 - 12 - 88 - 12 - 140, 16, 360, 40, "поиск", fills=[SOFT], cornerRadius=6)
    d.txt(search, "найти лампу, стол, учебник…", 12, 11, w=336, size=13, color=MUTED)
    d.btn(h, "Войти", w - m - 140 - 12 - 88, 16, 88, 40, filled=False)
    d.btn(h, "Сдать вещь", w - m - 140, 16, 140, 40, filled=True)
    return h


def header_phone(d: Doc, parent, title="ЧЕРДАК", burger=True) -> int:
    h = d.frame(parent, 0, 0, PHONE_W, 56, "шапка", fills=[WHITE])
    d.rect(h, 0, 55, PHONE_W, 1, "rule", fill=LINE)
    d.txt(h, title, 16, 18, size=16, style="Bold")
    if burger:
        d.burger(h, PHONE_W - 16 - 24, 16)
    else:
        d.close_icon(h, PHONE_W - 16 - 24, 16)
    return h


def footer_desk(d: Doc, parent, y, w) -> int:
    m = DESK_M
    f = d.frame(parent, 0, y, w, 88, "подвал", fills=[SOFT], strokes=[LINE])
    d.txt(f, "Чердак · обмен вещами в общежитии", m, 24, size=13, style="Medium")
    d.txt(f, "Правила  ·  Безопасность  ·  Контакты  ·  Telegram", m, 48, w=800, size=12, color=MUTED)
    d.txt(f, "© 2026", w - m - 80, 36, w=80, size=12, color=MUTED, align="right")
    return f


def footer_phone(d: Doc, parent, y) -> int:
    f = d.frame(parent, 0, y, PHONE_W, 96, "подвал", fills=[SOFT])
    d.txt(f, "Чердак", 16, 16, size=13, style="Bold")
    d.txt(f, "Правила · Безопасность · Telegram", 16, 40, w=358, size=11, color=MUTED)
    d.txt(f, "© 2026 общежитие №3", 16, 64, w=358, size=11, color=MUTED)
    return f


def build_desk_home(d: Doc, x, y) -> int:
    W, H = DESK_W, 1100
    m = DESK_M
    r = W - m
    label(d, x, y - 28, 800, "Desktop 1920 · Главная")
    p = d.frame(None, x, y, W, H, "Desktop · Главная", fills=[WHITE], clip=True)
    d.grid(p, DESK_GRID)
    header_desk(d, p, W)

    d.txt(p, "Вещи общаги, которые ещё живут", m, 112, w=620, size=36, style="Bold")
    d.txt(
        p,
        "Книги, техника, мебель и одежда от соседей по этажу. Без доставки из другого города и без цен как новых.",
        m,
        220,
        w=560,
        size=16,
        color=MUTED,
    )
    d.btn(p, "Сдать вещь", m, 310, 160, 44)
    d.btn(p, "Смотреть объявления", m + 172, 310, 200, 44, filled=False)
    d.txt(p, "124 объявления · 18 сегодня", m, 368, size=12, color=MUTED)
    d.photo(p, r - 600, 104, 600, 320, "hero")

    d.txt(p, "Категории", m, 460, size=20, style="SemiBold")
    cats = ["Книги", "Техника", "Одежда", "Мебель", "Посуда", "Прочее"]
    for i, c in enumerate(cats):
        d.chip(p, c, m + i * 136, 500, 124, 36)

    d.txt(p, "Свежие объявления", m, 564, size=20, style="SemiBold")
    d.txt(p, "все →", r - 80, 568, w=80, size=13, color=MUTED, align="right")
    items = [
        ("Настольная лампа IKEA", "800 ₽", "корпус Б"),
        ("Учебник по матану, 2-й курс", "350 ₽", "корпус А"),
        ("Стул деревянный, целый", "1 200 ₽", "корпус В"),
    ]
    for i, (t, pr, mname) in enumerate(items):
        listing_card(d, p, m + i * 432, 604, 416, t, pr, mname, 180)

    footer_desk(d, p, H - 88, W)
    d.paint_desk_grid(p, W, H)
    return p


def build_desk_list(d: Doc, x, y) -> int:
    W, H = DESK_W, 980
    m = DESK_M
    label(d, x, y - 28, 800, "Desktop 1920 · Объявления")
    p = d.frame(None, x, y, W, H, "Desktop · Объявления", fills=[WHITE], clip=True)
    d.grid(p, DESK_GRID)
    header_desk(d, p, W)
    d.txt(p, "Объявления", m, 100, size=28, style="Bold")
    d.txt(p, "124 вещи рядом с тобой", m, 140, size=14, color=MUTED)

    filt = d.frame(p, m, 184, 280, 620, "фильтры", fills=[SOFT], cornerRadius=8)
    d.txt(filt, "Фильтры", 16, 16, size=16, style="SemiBold")
    for i, t in enumerate(("Категория: все", "Цена: любая", "Корпус: любой", "Только сегодня")):
        d.chip(filt, t, 16, 56 + i * 44, 248, 36)
    d.btn(filt, "Сбросить", 16, 560, 248, 40, filled=False)

    items = [
        ("Настольная лампа IKEA", "800 ₽", "корпус Б"),
        ("Учебник по матану, 2-й курс", "350 ₽", "корпус А"),
        ("Стул деревянный, целый", "1 200 ₽", "корпус В"),
        ("Наушники, работают", "1 500 ₽", "корпус Б"),
        ("Чайник электрический", "600 ₽", "корпус А"),
        ("Куртка зимняя, M", "2 000 ₽", "корпус В"),
    ]
    for i, (t, pr, meta) in enumerate(items):
        col, row = i % 3, i // 3
        listing_card(d, p, m + 296 + col * 334, 184 + row * 340, 316, t, pr, meta, 160)
    footer_desk(d, p, H - 88, W)
    d.paint_desk_grid(p, W, H)
    return p


def build_desk_detail(d: Doc, x, y) -> int:
    W, H = DESK_W, 980
    m = DESK_M
    label(d, x, y - 28, 800, "Desktop 1920 · Карточка")
    p = d.frame(None, x, y, W, H, "Desktop · Карточка", fills=[WHITE], clip=True)
    d.grid(p, DESK_GRID)
    header_desk(d, p, W)
    d.txt(p, "← ко всем объявлениям", m, 96, size=13, color=MUTED)
    d.photo(p, m, 132, 720, 480, "фото вещи")
    info_x = m + 744
    d.txt(p, "Настольная лампа IKEA", info_x, 132, w=520, size=28, style="Bold")
    d.txt(p, "800 ₽", info_x, 180, size=24, style="SemiBold")
    d.txt(p, "корпус Б · комната 214 · вчера", info_x, 220, w=520, size=13, color=MUTED)
    d.txt(
        p,
        "Лампа из прошлого года, плафон целый, патрон не люфтит. Отдаю вместе с лампочкой. Самовывоз после пар.",
        info_x,
        256,
        w=520,
        size=14,
        color=INK,
    )
    seller = d.frame(p, info_x, 380, 520, 64, "продавец", fills=[SOFT], cornerRadius=8)
    d.rect(seller, 12, 12, 40, 40, "аватар", fill=IMG, cornerRadius=20)
    d.txt(seller, "Маша, 3 курс", 64, 12, size=14, style="Medium")
    d.txt(seller, "на Чердаке с сентября", 64, 34, size=12, color=MUTED)
    d.btn(p, "Написать в Telegram", info_x, 468, 240, 44)
    d.btn(p, "Пожаловаться", info_x + 252, 468, 160, 44, filled=False)
    d.txt(p, "Похожие", m, 640, size=18, style="SemiBold")
    for i, t in enumerate(("Торшер", "Настольная лампа", "Гирлянда")):
        listing_card(d, p, m + i * 432, 676, 416, t, "от 400 ₽", "корпус А", 100)
    footer_desk(d, p, H - 88, W)
    d.paint_desk_grid(p, W, H)
    return p


def build_desk_form(d: Doc, x, y) -> int:
    W, H = DESK_W, 900
    m = DESK_M
    label(d, x, y - 28, 800, "Desktop 1920 · Сдать вещь")
    p = d.frame(None, x, y, W, H, "Desktop · Сдать вещь", fills=[WHITE], clip=True)
    d.grid(p, DESK_GRID)
    header_desk(d, p, W)
    d.txt(p, "Сдать вещь", m, 104, size=28, style="Bold")
    d.txt(p, "Объявление увидят соседи по кампусу. Модерация — в течение дня.", m, 144, w=720, size=14, color=MUTED)
    d.field(p, "Название", "Настольная лампа, почти новая", m, 200, 620)
    d.field(p, "Категория", "Техника", m + 640, 200, 300)
    d.field(p, "Цена, ₽", "800", m + 960, 200, 320)
    d.field(p, "Корпус и комната", "Б, 214", m, 292, 620)
    d.field(p, "Telegram", "@masha", m + 640, 292, 640)
    d.field(p, "Описание", "Состояние, комплектация, когда забрать…", m, 384, 1280, 120)
    d.photo(p, m, 524, 200, 140, "фото 1")
    d.photo(p, m + 216, 524, 200, 140, "фото 2")
    add = d.frame(p, m + 432, 524, 200, 140, "+ добавить фото", fills=[SOFT], cornerRadius=4)
    d.txt(add, "+ фото", 0, 60, w=200, size=13, color=MUTED, align="center")
    d.btn(p, "Опубликовать", m, 692, 200, 44)
    d.btn(p, "Сохранить черновик", m + 212, 692, 200, 44, filled=False)
    footer_desk(d, p, H - 88, W)
    d.paint_desk_grid(p, W, H)
    return p


def build_phone_home(d: Doc, x, y) -> int:
    H = 1700
    label(d, x, y - 28, 390, "iPhone 14 · 390pt · Главная")
    p = d.frame(None, x, y, PHONE_W, H, "iPhone 14 · Главная", fills=[WHITE], clip=True, cornerRadius=24)
    d.grid(p, PHONE_GRID)
    header_phone(d, p)

    search = d.frame(p, 16, 68, 358, 40, "поиск", fills=[SOFT], cornerRadius=6)
    d.txt(search, "найти лампу, стол…", 12, 11, w=334, size=13, color=MUTED)

    d.txt(p, "Вещи общаги, которые ещё живут", 16, 124, w=358, size=24, style="Bold")
    d.txt(
        p,
        "Книги, техника и мебель от соседей. Без доставки из другого города.",
        16,
        196,
        w=358,
        size=14,
        color=MUTED,
    )
    d.btn(p, "Сдать вещь", 16, 268, 358, 44)
    d.btn(p, "Смотреть объявления", 16, 320, 358, 44, filled=False)
    d.txt(p, "124 объявления · 18 сегодня", 16, 376, w=358, size=12, color=MUTED)
    d.photo(p, 16, 404, 358, 200, "hero")

    d.txt(p, "Категории", 16, 624, size=16, style="SemiBold")
    cats = ["Книги", "Техника", "Одежда", "Мебель", "Посуда", "Прочее"]
    for i, c in enumerate(cats):
        col, row = i % 3, i // 3
        d.chip(p, c, 16 + col * 118, 656 + row * 40, 110, 32)

    d.txt(p, "Свежие объявления", 16, 752, size=16, style="SemiBold")
    items = [
        ("Настольная лампа IKEA", "800 ₽", "корпус Б"),
        ("Учебник по матану, 2-й курс", "350 ₽", "корпус А"),
        ("Стул деревянный, целый", "1 200 ₽", "корпус В"),
    ]
    yy = 788
    for t, pr, m in items:
        listing_card(d, p, 16, yy, 358, t, pr, m, 150)
        yy += 150 + 88 + 12
    footer_phone(d, p, H - 96)
    d.paint_phone_grid(p, H)
    return p


def build_phone_list(d: Doc, x, y) -> int:
    H = 1360
    label(d, x, y - 28, 390, "iPhone 14 · 390pt · Объявления")
    p = d.frame(None, x, y, PHONE_W, H, "iPhone 14 · Объявления", fills=[WHITE], clip=True, cornerRadius=24)
    d.grid(p, PHONE_GRID)
    header_phone(d, p)
    d.txt(p, "Объявления", 16, 68, size=22, style="Bold")
    d.txt(p, "124 вещи рядом", 16, 100, size=13, color=MUTED)
    for i, t in enumerate(("Все", "Книги", "Техника", "Мебель")):
        d.chip(p, t, 16 + i * 90, 132, 84, 32)
    items = [
        ("Настольная лампа IKEA", "800 ₽", "корпус Б"),
        ("Учебник по матану, 2-й курс", "350 ₽", "корпус А"),
        ("Стул деревянный, целый", "1 200 ₽", "корпус В"),
        ("Наушники, работают", "1 500 ₽", "корпус Б"),
    ]
    yy = 180
    for t, pr, m in items:
        listing_card(d, p, 16, yy, 358, t, pr, m, 140)
        yy += 140 + 88 + 12
    footer_phone(d, p, H - 96)
    d.paint_phone_grid(p, H)
    return p


def build_phone_detail(d: Doc, x, y) -> int:
    H = 1180
    label(d, x, y - 28, 390, "iPhone 14 · 390pt · Карточка")
    p = d.frame(None, x, y, PHONE_W, H, "iPhone 14 · Карточка", fills=[WHITE], clip=True, cornerRadius=24)
    d.grid(p, PHONE_GRID)
    header_phone(d, p)
    d.txt(p, "← ко всем объявлениям", 16, 64, size=12, color=MUTED)
    d.photo(p, 16, 92, 358, 240, "фото вещи")
    d.txt(p, "Настольная лампа IKEA", 16, 348, w=358, size=22, style="Bold")
    d.txt(p, "800 ₽", 16, 388, size=20, style="SemiBold")
    d.txt(p, "корпус Б · комната 214 · вчера", 16, 420, w=358, size=12, color=MUTED)
    d.txt(
        p,
        "Лампа из прошлого года, плафон целый, патрон не люфтит. Отдаю вместе с лампочкой. Самовывоз после пар.",
        16,
        448,
        w=358,
        size=14,
    )
    seller = d.frame(p, 16, 560, 358, 64, "продавец", fills=[SOFT], cornerRadius=8)
    d.rect(seller, 12, 12, 40, 40, "аватар", fill=IMG, cornerRadius=20)
    d.txt(seller, "Маша, 3 курс", 64, 12, size=14, style="Medium")
    d.txt(seller, "на Чердаке с сентября", 64, 34, size=12, color=MUTED)
    d.btn(p, "Написать в Telegram", 16, 640, 358, 44)
    d.btn(p, "Пожаловаться", 16, 692, 358, 40, filled=False)
    d.txt(p, "Похожие", 16, 752, size=16, style="SemiBold")
    listing_card(d, p, 16, 784, 358, "Торшер", "от 400 ₽", "корпус А", 120)
    footer_phone(d, p, H - 96)
    d.paint_phone_grid(p, H)
    return p


def build_phone_form(d: Doc, x, y) -> int:
    H = 1180
    label(d, x, y - 28, 390, "iPhone 14 · 390pt · Сдать вещь")
    p = d.frame(None, x, y, PHONE_W, H, "iPhone 14 · Сдать вещь", fills=[WHITE], clip=True, cornerRadius=24)
    d.grid(p, PHONE_GRID)
    header_phone(d, p)
    d.txt(p, "Сдать вещь", 16, 68, size=22, style="Bold")
    d.txt(p, "Увидят соседи по кампусу. Модерация — в течение дня.", 16, 100, w=358, size=13, color=MUTED)
    d.field(p, "Название", "Настольная лампа, почти новая", 16, 148, 358)
    d.field(p, "Категория", "Техника", 16, 228, 358)
    d.field(p, "Цена, ₽", "800", 16, 308, 170)
    d.field(p, "Корпус", "Б, 214", 204, 308, 170)
    d.field(p, "Telegram", "@masha", 16, 388, 358)
    d.field(p, "Описание", "Состояние, когда забрать…", 16, 468, 358, 100)
    d.photo(p, 16, 580, 110, 90, "фото 1")
    d.photo(p, 138, 580, 110, 90, "фото 2")
    plus = d.frame(p, 260, 580, 110, 90, "+ фото", fills=[SOFT], cornerRadius=4)
    d.txt(plus, "+", 0, 34, w=110, size=20, color=MUTED, align="center")
    d.btn(p, "Опубликовать", 16, 692, 358, 44)
    d.btn(p, "Черновик", 16, 744, 358, 40, filled=False)
    footer_phone(d, p, H - 96)
    d.paint_phone_grid(p, H)
    return p


def build_phone_menu(d: Doc, x, y) -> int:
    H = 844
    label(d, x, y - 28, 390, "iPhone 14 · 390×844 · Меню")
    p = d.frame(None, x, y, PHONE_W, H, "iPhone 14 · Меню", fills=["#1A1A1ACC"], clip=True, cornerRadius=24)
    d.grid(p, PHONE_GRID)
    panel = d.frame(p, 0, 0, PHONE_W, H, "панель", fills=[WHITE], strokes=[LINE])
    header_phone(d, panel, burger=False)
    d.txt(panel, "Меню", 16, 72, size=13, color=MUTED)
    links = [
        ("Объявления", "124"),
        ("Категории", ""),
        ("Как это работает", ""),
        ("Войти", ""),
    ]
    for i, (t, badge) in enumerate(links):
        yy = 108 + i * 56
        d.txt(panel, t, 16, yy, size=20, style="Medium")
        if badge:
            d.txt(panel, badge, 280, yy + 4, w=90, size=13, color=MUTED, align="right")
        d.rect(panel, 16, yy + 40, 358, 1, f"div{i}", fill="#E0E0E0")
    d.btn(panel, "Сдать вещь", 16, 360, 358, 48)
    footer_phone(d, panel, H - 96)
    d.paint_phone_grid(p, H)
    return p


def build_legend(d: Doc, x, y) -> int:
    f = d.frame(None, x, y, 2880, 150, "легенда", fills=[WHITE], cornerRadius=8)
    d.txt(f, "Чердак — адаптивные вайрфреймы", 24, 20, size=22, style="Bold")
    d.txt(
        f,
        "Задание 6 · сайт обмена вещами в общежитии · десктоп 1920 и iPhone 14 (390 pt). "
        "Телефонные экраны удлинены, чтобы показать всю страницу; меню — точный 390×844.",
        24,
        52,
        w=2800,
        size=13,
        color=MUTED,
    )
    d.txt(
        f,
        "Сетка iPhone 14: 8 колонок · Stretch · margin 16 · gutter 10 · #FF0000 10%.   "
        "Сетка Desktop: 12 колонок · Stretch · margin 320 · gutter 10 · #FF0000 10%.   "
        "Адаптив: поля меньше → контент вниз-налево → элементы меньше → нав в бургер.",
        24,
        92,
        w=2800,
        size=13,
        color=INK,
    )
    return f


def main() -> int:
    d = Doc()
    d.set(1, name="Чердак", fills=["#DCDCDC"])
    d.cmds.append({"command": "view.layoutGrids", "params": {"on": True}})

    build_legend(d, 80, 80)

    # rows: desktop left, matching phones right
    desk_x = 80
    phone_x = desk_x + DESK_W + 80
    menu_x = phone_x + PHONE_W + 80
    row1 = 300
    build_desk_home(d, desk_x, row1)
    build_phone_home(d, phone_x, row1)
    build_phone_menu(d, menu_x, row1)

    row2 = 300 + 1700 + 80
    build_desk_list(d, desk_x, row2)
    build_phone_list(d, phone_x, row2)

    row3 = row2 + 1360 + 80
    build_desk_detail(d, desk_x, row3)
    build_phone_detail(d, phone_x, row3)

    row4 = row3 + 1180 + 80
    build_desk_form(d, desk_x, row4)
    build_phone_form(d, phone_x, row4)

    SCRIPT.write_text(json.dumps(d.cmds, ensure_ascii=False), encoding="utf-8")
    print(f"commands: {len(d.cmds)}  next_id: {d.n}  script: {SCRIPT}")

    r = subprocess.run(
        [
            "figcraft-cli",
            "run",
            str(SCRIPT),
            "--out",
            str(OUT),
            "--automation-write-root",
            str(ROOT),
            "--automation-write-root",
            "/home/undeadguy/orca/workspaces/ПАРЫ/d6",
            "--automation-write-root",
            "/home/undeadguy/ArtCraft/FigCraft",
        ],
        capture_output=True,
        text=True,
    )
    Path("/tmp/cherdak-run.out").write_text(r.stdout or "", encoding="utf-8")
    Path("/tmp/cherdak-run.err").write_text(r.stderr or "", encoding="utf-8")
    if r.returncode != 0:
        print("figcraft-cli run failed", r.returncode, file=sys.stderr)
        print(r.stderr[-3000:], file=sys.stderr)
        print(r.stdout[-2000:], file=sys.stderr)
        return r.returncode
    bad = []
    for line in r.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("ok") is False:
            bad.append(obj)
    if bad:
        print("failed steps:", json.dumps(bad[:8], ensure_ascii=False)[:4000])
        return 1
    print("wrote", OUT, "bytes", OUT.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
