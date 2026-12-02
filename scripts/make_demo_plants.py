"""Generate fictional demo plants in other industries, in the same Excel layout as the case data pack.

Every company, person and figure here is invented. Each plant hides one problem in its shift log, the way a
real plant would: a defect spike, a copied meter reading, a chamber heated while empty, a missed inspection.
Run: `uv run python scripts/make_demo_plants.py` → dataset/demo_plants/*.xlsx (deterministic, seeded).
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook

OUT = Path(__file__).resolve().parent.parent / "dataset" / "demo_plants"

# name, industry, unit (Russian), product, price, material, staff, salary, nominal/day, tariffs, nodes, story
PLANTS = [
    {
        "file": "almaty_nan_bakery.xlsx", "title": "ТОО «Алматы Нан» (хлебозавод)", "industry": "bakery",
        "unit": "шт", "product": "Батон нарезной 400 г", "price": 180, "material": 72, "staff": 22, "salary": 320000,
        "nominal": 28000, "day": 38.6, "night": 13.9, "norm": 0.015, "motohours": 1910, "interval": 2000,
        "repair": 900000,
        "nodes": [("Тестомес спиральный", 22, "Производительность 600 кг/ч"),
                  ("Тестоделитель-пресс", 7.5, "Производительность 1900 шт/ч, ТО каждые 2000 моточасов"),
                  ("Ротационная печь", 95, "2 цикла по 6 ч (520 кВт·ч/цикл) + 2 ч холостой прогрев/сут"),
                  ("Линия упаковки хлеба", 6, "Производительность 2200 шт/ч")],
        "story": "defect_spike", "spike_note": "Подгорание нижней корки, датчик печи",
    },
    {
        "file": "karaganda_metal_works.xlsx", "title": "ТОО «Караганда Металл Конструкция»", "industry": "metal_fabrication",
        "unit": "шт", "product": "Стеллажная стойка 2 м", "price": 38000, "material": 21500, "staff": 18, "salary": 410000,
        "nominal": 440, "day": 36.2, "night": 12.7, "norm": 0.01, "motohours": 3870, "interval": 4000,
        "repair": 2400000,
        "nodes": [("Плазменная резка ЧПУ", 60, "Производительность 40 шт/ч"),
                  ("Листогибочный пресс", 22, "Производительность 30 шт/ч, ТО каждые 4000 моточасов"),
                  ("Сварочный участок", 48, "Производительность 29 шт/ч"),
                  ("Камера покраски", 75, "2 цикла по 4 ч (300 кВт·ч/цикл) + 1.5 ч холостой прогрев/сут")],
        "story": "copied_energy",
    },
    {
        "file": "shymkent_su_beverages.xlsx", "title": "ТОО «Шымкент Су» (розлив воды)", "industry": "beverages",
        "unit": "шт", "product": "Вода 1,5 л", "price": 115, "material": 52, "staff": 14, "salary": 300000,
        "nominal": 22000, "day": 35.1, "night": 12.2, "norm": 0.008, "motohours": 4985, "interval": 5000,
        "repair": 3100000,
        "nodes": [("Резервуар очищенной воды", 4, "Объём 30 м³"),
                  ("Выдувной пресс-автомат", 55, "Производительность 1600 шт/ч, ТО каждые 5000 моточасов"),
                  ("Линия розлива и укупорки", 18, "Производительность 1500 шт/ч"),
                  ("Термоусадочная упаковка", 24, "Производительность 2000 шт/ч")],
        "story": "wear",
    },
    {
        "file": "aktobe_kirpich_brick.xlsx", "title": "ТОО «Актобе Кирпич»", "industry": "brick",
        "unit": "шт", "product": "Кирпич керамический М150", "price": 78, "material": 27, "staff": 26, "salary": 340000,
        "nominal": 52000, "day": 33.4, "night": 11.8, "norm": 0.025, "motohours": 2650, "interval": 3000,
        "repair": 4500000,
        "nodes": [("Дробилка глины", 37, "Производительность 9 т/ч"),
                  ("Смеситель двухвальный", 30, "Производительность 10 т/ч"),
                  ("Ленточный пресс-экструдер", 110, "Производительность 3600 шт/ч, ТО каждые 3000 моточасов"),
                  ("Туннельная печь обжига", 160, "1 цикла по 16 ч (2600 кВт·ч/цикл) + 4 ч холостой прогрев/сут"),
                  ("Линия упаковки на поддоны", 8, "Производительность 5000 шт/ч")],
        "story": "idle_heat",
    },
    {
        "file": "kostanay_blok_concrete.xlsx", "title": "ТОО «Костанай Блок» (газоблок и плитка)", "industry": "concrete_jbi",
        "unit": "м²", "product": "Плитка 6 см", "price": 4050, "material": 1780, "staff": 12, "salary": 380000,
        "nominal": 1100, "day": 37.9, "night": 13.6, "norm": 0.02, "motohours": 230, "interval": 500,
        "repair": 900000,
        "nodes": [("Бетоносмесительный узел", 37, "Производительность 12 м³/ч"),
                  ("Вибропресс формовки", 26, "Производительность 85 м²/ч, ТО каждые 500 моточасов"),
                  ("Камера пропаривания", 48, "2 цикла по 6 ч (300 кВт·ч/цикл) + 1 ч холостой прогрев/сут"),
                  ("Линия упаковки", 4, "Паллетирование")],
        "story": "night_shift",
    },
]


def params_sheet(wb: Workbook, p: dict) -> None:
    ws = wb.active
    ws.title = "1_Параметры_и_Экономика"
    u = p["unit"]
    rows = [
        (p["title"], None, None, None, None), (None,) * 5,
        ("Категория", "Параметр", "Значение", "Ед. изм.", "Примечание"),
        ("Режим работы", "Количество смен в сутки", 2, "смен", "08:00-16:00 и 16:00-24:00"),
        ("Режим работы", "Продолжительность смены", 8, "ч", ""),
        ("Режим работы", "Рабочих дней в месяце", 22, "дней", ""),
        ("Тарифы ЭЭ", "Дневной тариф (07:00 - 23:00)", p["day"], "₸/кВт·ч", "Без НДС"),
        ("Тарифы ЭЭ", "Ночной тариф (23:00 - 07:00)", p["night"], "₸/кВт·ч", ""),
        ("Продукция", "Номинальный выпуск в сутки", p["nominal"], f"{u}/сут", p["product"]),
        ("Продукция", "Отпускная цена (без НДС)", p["price"], f"₸/{u}", ""),
        ("Затраты", f"Сырье и материалы на 1 {u}", p["material"], f"₸/{u}", ""),
        ("Затраты", "Цеховой персонал", p["staff"], "чел.", ""),
        ("Затраты", "Средний оклад на 1 чел.", p["salary"], "₸/мес", ""),
        ("Затраты", "Итого ФОТ с налогами и отчислениями", round(p["staff"] * p["salary"] * 1.12, -3), "₸/мес", ""),
    ]
    for i, (name, kw, note) in enumerate(p["nodes"], 1):
        rows.append(("Оборудование", f"Узел {i}: {name}", kw, "кВт", note))
    rows += [
        ("Риски и ТО", "Нормативный брак (бенчмарк РК)", p["norm"], "доля", ""),
        ("Риски и ТО", "Накопленные моточасы основного оборудования", p["motohours"], "моточасов",
         f"ТО каждые {p['interval']} моточасов"),
        ("Риски и ТО", "Стоимость внепланового ремонта", p["repair"], "₸", "Разовый ущерб, в месячные потери не входит"),
    ]
    for r in rows:
        ws.append(list(r))


def log_sheet(wb: Workbook, p: dict, rnd: random.Random) -> None:
    ws = wb.create_sheet("2_Сменный_журнал")
    u = p["unit"]
    ws.append([f"ПРОИЗВОДСТВЕННЫЙ ЖУРНАЛ ЗА МЕСЯЦ — {p['title']}"] + [None] * 10)
    ws.append([None] * 11)
    ws.append(["Дата", "Смена", f"Выпуск план ({u})", f"Выпуск факт ({u})", f"Брак ({u})", "Доля брака (%)",
               "ЭЭ основное оборудование (кВт·ч)", "ЭЭ печь / камера (кВт·ч)", "Холостой прогрев (ч)",
               "Моточасы (накоп.)", "Статус / Замечания мастера"])
    plan = p["nominal"] / 2
    main_kw = sum(kw for n, kw, _ in p["nodes"] if "печь" not in n.lower() and "камер" not in n.lower())
    heat = next(((kw, note) for n, kw, note in p["nodes"] if "печь" in n.lower() or "камер" in n.lower()), None)
    mh = p["motohours"] - 22 * 2 * 8 * 0.9
    day, k, story = date(2026, 10, 1), 0, p["story"]
    while k < 22:
        if day.weekday() < 5 or p["industry"] in ("bakery", "beverages"):
            for s in (1, 2):
                late = k >= 15
                fact = round(plan * rnd.uniform(0.9, 0.99))
                rate = p["norm"] * rnd.uniform(0.7, 1.1)
                note = "Штатный режим"
                if story == "defect_spike" and late:
                    rate, note = p["norm"] * rnd.uniform(3.5, 4.5), p["spike_note"]
                if story == "wear":
                    rate = p["norm"] * (0.8 + k / 22 * 3)
                    note = "Износ пресс-форм" if k > 14 else note
                if story == "night_shift" and s == 2:
                    fact, note = round(plan * rnd.uniform(0.72, 0.8)), "Вторая смена: нехватка операторов"
                defect = round(fact * rate)
                e_main = round(main_kw * 8 * rnd.uniform(0.62, 0.7))
                if story == "copied_energy":
                    e_main, note = round(main_kw * 8 * 0.66), note
                idle = round(rnd.uniform(0.4, 0.6) * (2.6 if story == "idle_heat" else 1), 2)
                e_heat = round(heat[0] * 8 * rnd.uniform(0.7, 0.8) + heat[0] * idle) if heat else None
                mh += 8 * rnd.uniform(0.85, 0.95)
                ws.append([day.isoformat(), f"Смена {s}", plan, fact, defect, f"=E{ws.max_row + 1}/D{ws.max_row + 1}",
                           e_main, e_heat, idle if heat else None, round(mh), note])
            k += 1
        day += timedelta(days=1)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(PLANTS):
        wb = Workbook()
        params_sheet(wb, p)
        log_sheet(wb, p, random.Random(100 + i))
        wb.save(OUT / p["file"])
        print("wrote", OUT / p["file"])


if __name__ == "__main__":
    main()
