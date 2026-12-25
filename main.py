import csv
import sqlite3
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import filedialog, messagebox, ttk
import os

from auth import AuthWindow
from database import connect, init_db
import ctypes
try:
    getattr(ctypes.windll.shcore, "SetProcessDpiAwareness")(1)
except Exception:
    try:
        getattr(ctypes.windll.user32, "SetProcessDPIAware")()
    except Exception:
        pass

from theme import (
    BG, CARD_BG, CARD_BG_ALT, CRIMSON, CRIMSON_HOVER, HEADER_BG,
    MUTED, PANEL_BG, TEXT, BRAND_LEFT, BRAND_RIGHT,
    apply_bunko_theme, heading_font, build_brand, make_header, enable_dark_titlebar
)

class DashboardTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, padding=18)
        self.app = app
        self._build()
        self.refresh()

    def _build(self):
        self.hero = tk.Frame(self, bg=PANEL_BG, padx=30, pady=26,
                             highlightthickness=1, highlightbackground="#2B2B35")
        self.hero.pack(fill="x", pady=(0, 16))

        title_row = tk.Frame(self.hero, bg=PANEL_BG)
        title_row.pack(pady=(6, 12))
        tk.Label(title_row, text="Добро пожаловать в ", bg=PANEL_BG, fg="#FFFFFF",
                 font=heading_font(self, 20)).pack(side="left")
        build_brand(title_row, PANEL_BG, size=22).pack(side="left", padx=(4, 0))

        tk.Frame(self.hero, bg="#343440", height=1, width=460).pack(pady=(0, 14))

        self.lbl_welcome = tk.Label(self.hero, text="", bg=PANEL_BG, fg=TEXT,
                                    font=("Segoe UI", 10))
        self.lbl_welcome.pack()

        tiles = tk.Frame(self, bg=BG)
        tiles.pack(fill="x", pady=(0, 16))

        self.tile_cars, self.lbl_cars_sub = self._make_tile(
            tiles, "🚗  Все автомобили", "Автопарк и статусы"
        )
        if self.app.role == "operator":
            self.tile_second, self.lbl_second_sub = self._make_tile(
                tiles, "👤  Клиенты", "База арендаторов"
            )
        else:
            self.tile_second, self.lbl_second_sub = self._make_tile(
                tiles, "📋  Моя аренда", "Ваши бронирования"
            )
        self.tile_rentals, self.lbl_rentals_sub = self._make_tile(
            tiles, "📋  Аренда", "Активные бронирования"
        )

        self.tile_cars.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.tile_second.pack(side="left", fill="both", expand=True, padx=10)
        self.tile_rentals.pack(side="left", fill="both", expand=True, padx=(10, 0))

        self.tile_cars.bind("<Button-1>", lambda e: self.app.select_tab("Автомобили"))
        if self.app.role == "operator":
            self.tile_second.bind("<Button-1>", lambda e: self.app.select_tab("Клиенты"))
        else:
            self.tile_second.bind("<Button-1>", lambda e: self.app.select_tab("Аренда"))
        self.tile_rentals.bind("<Button-1>", lambda e: self.app.select_tab("Аренда"))

    def _make_tile(self, parent, title, subtitle):
        card = tk.Frame(parent, bg=CARD_BG, padx=16, pady=14,
                        highlightthickness=1, highlightbackground="#2B2B35")
        tk.Frame(card, bg=CRIMSON, width=4).pack(side="left", fill="y", padx=(0, 12))
        text_wrap = tk.Frame(card, bg=CARD_BG)
        text_wrap.pack(side="left", fill="both", expand=True)
        tk.Label(text_wrap, text=title, bg=CARD_BG, fg="#FFFFFF",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        lbl_sub = tk.Label(text_wrap, text=subtitle, bg=CARD_BG, fg=MUTED,
                           font=("Segoe UI", 9))
        lbl_sub.pack(anchor="w", pady=(4, 0))
        return card, lbl_sub

    def refresh(self):
        conn = connect()
        total = conn.execute("SELECT COUNT(*) FROM cars").fetchone()[0]
        free = conn.execute("SELECT COUNT(*) FROM cars WHERE status='Свободен'").fetchone()[0]

        role_label = "operator" if self.app.role == "operator" else "client"
        self.lbl_welcome.configure(
            text=f"Привет, {self.app.username}! Твоя роль: {role_label}."
        )
        self.lbl_cars_sub.configure(text=f"Всего: {total}  •  Свободно: {free}")

        if self.app.role == "operator":
            clients = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
            rentals = conn.execute("SELECT COUNT(*) FROM rentals").fetchone()[0]
            active = conn.execute(
                "SELECT COUNT(*) FROM rentals WHERE status IN ('Новая','Подтверждена','Оплачена')"
            ).fetchone()[0]
            self.lbl_second_sub.configure(text=f"Арендаторов в БД: {clients}")
            self.lbl_rentals_sub.configure(text=f"Всего: {rentals}  •  Активных: {active}")
        else:
            cid = self.app.client_id
            if cid:
                mine = conn.execute(
                    "SELECT COUNT(*) FROM rentals WHERE client_id=?", (cid,)
                ).fetchone()[0]
                active = conn.execute(
                    "SELECT COUNT(*) FROM rentals WHERE client_id=? AND status IN ('Новая','Подтверждена','Оплачена')",
                    (cid,),
                ).fetchone()[0]
            else:
                mine = active = 0
            self.lbl_second_sub.configure(text=f"Ваших броней: {mine}")
            self.lbl_rentals_sub.configure(text=f"Моих аренд: {mine}  •  Активных: {active}")
        conn.close()

class FormDialog(tk.Toplevel):
    def __init__(self, master, title, fields, initial=None):
        super().__init__(master)
        self.title(title)
        self.result = None
        initial = initial or {}

        self.transient(master)
        self.grab_set()

        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        self.widgets = {}

        for row, f in enumerate(fields):
            key, label, kind = f["key"], f["label"], f.get("kind", "entry")
            ttk.Label(body, text=label).grid(
                row=row, column=0, sticky="w", padx=(0, 8), pady=4
            )

            if kind == "text":
                w = tk.Text(body, width=40, height=4)
                if initial.get(key):
                    w.insert("1.0", initial[key])
            elif kind == "choice":
                w = ttk.Combobox(
                    body,
                    values=f.get("choices", []),
                    state="readonly",
                    width=40,
                )
                val = initial.get(key, f.get("default", ""))
                if val is not None:
                    w.set(str(val))
            else:
                w = ttk.Entry(body, width=42)
                if initial.get(key) is not None:
                    w.insert(0, str(initial[key]))

            w.grid(row=row, column=1, sticky="we", pady=4)
            self.widgets[key] = (kind, w)

        btns = ttk.Frame(self, padding=(10, 0, 10, 10))
        btns.pack(fill="x")
        ttk.Button(btns, text="Сохранить", style="Accent.TButton", command=self.on_ok).pack(side="right", padx=4)
        ttk.Button(btns, text="Отмена", style="Secondary.TButton", command=self.destroy).pack(side="right")
        enable_dark_titlebar(self)
        self.wait_window(self)

    def on_ok(self):
        res = {}
        for key, (kind, w) in self.widgets.items():
            if kind == "text":
                res[key] = w.get("1.0", "end").strip()
            else:
                res[key] = w.get().strip()
        self.result = res
        self.destroy()


def ask_form(master, title, fields, initial=None):
    return FormDialog(master, title, fields, initial).result


class CarsTab(ttk.Frame):
    CLASSES = ["Эконом", "Комфорт", "Бизнес", "SUV"]
    TRANSMISSIONS = ["АКПП", "МКПП"]
    STATUSES = ["Свободен", "Арендован", "На обслуживании"]

    FIELDS = [
        {"key": "brand",        "label": "Марка",              "kind": "entry"},
        {"key": "model",        "label": "Модель",             "kind": "entry"},
        {"key": "year",         "label": "Год выпуска",        "kind": "entry"},
        {"key": "plate_number", "label": "Госномер",           "kind": "entry"},
        {"key": "vin",          "label": "VIN-код",            "kind": "entry"},
        {"key": "car_class",    "label": "Класс",              "kind": "choice",
         "choices": CLASSES, "default": "Эконом"},
        {"key": "transmission", "label": "Коробка передач",    "kind": "choice",
         "choices": TRANSMISSIONS, "default": "АКПП"},
        {"key": "seats",        "label": "Кол-во мест",        "kind": "entry"},
        {"key": "daily_rate",   "label": "Цена за сутки, ₽",   "kind": "entry"},
        {"key": "status",       "label": "Статус",             "kind": "choice",
         "choices": STATUSES, "default": "Свободен"},
    ]

    def __init__(self, master, app=None):
        super().__init__(master, padding=6)
        self.app = app
        self.is_client = app is not None and app.role == "client"
        self._build()
        self.refresh()

    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))

        if self.is_client:
            ttk.Button(bar, text="Забронировать", style="Accent.TButton",
                       command=self.book_selected).pack(side="left", padx=3)
            ttk.Button(bar, text="Обновить", style="Secondary.TButton",
                       command=self.refresh).pack(side="left", padx=3)
        else:
            ttk.Button(bar, text="Добавить", style="Accent.TButton", command=self.add).pack(side="left", padx=3)
            ttk.Button(bar, text="Изменить", style="Secondary.TButton", command=self.edit).pack(side="left", padx=3)
            ttk.Button(bar, text="Удалить",  style="Danger.TButton", command=self.remove).pack(side="left", padx=3)
            ttk.Button(bar, text="Обновить", style="Secondary.TButton", command=self.refresh).pack(side="left", padx=3)

        ttk.Label(bar, text="Статус:").pack(side="left", padx=(16, 2))
        self.filter = ttk.Combobox(
            bar, state="readonly", width=18, values=["Все"] + self.STATUSES
        )
        self.filter.set("Все")
        self.filter.pack(side="left")
        self.filter.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        cols = ["ID", "Марка", "Модель", "Год", "Госномер", "Класс",
                "КПП", "Мест", "Цена/сутки, ₽", "Статус"]
        widths = [45, 110, 110, 55, 100, 90, 60, 55, 110, 130]
        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="w")

        self.tree.tag_configure("odd", background="#15151A")
        self.tree.tag_configure("even", background="#1B1B22")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self._on_double_click)

    def refresh(self):
        sql = """
            SELECT id, brand, model, year, plate_number, car_class,
                   transmission, seats, daily_rate, status
              FROM cars
        """
        params = ()
        if self.filter.get() and self.filter.get() != "Все":
            sql += " WHERE status = ?"
            params = (self.filter.get(),)
        sql += " ORDER BY id"

        conn = connect()
        try:
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()

        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(rows):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=(
                r["id"], r["brand"], r["model"], r["year"],
                r["plate_number"], r["car_class"], r["transmission"],
                r["seats"], f'{r["daily_rate"]:.0f}', r["status"]
            ), tags=(tag,))

    def _selected_id(self):
        s = self.tree.selection()
        if not s:
            messagebox.showinfo("Внимание", "Выберите автомобиль")
            return None
        return int(self.tree.item(s[0], "values")[0])

    def _on_double_click(self, _e):
        if not self.tree.selection():
            return
        if self.is_client:
            self.book_selected()
        else:
            self.edit()

    def _validate(self, data):
        required = ("brand", "model", "plate_number", "vin")
        if any(not data[k] for k in required):
            messagebox.showerror(
                "Ошибка", "Марка, модель, госномер и VIN обязательны"
            )
            return None
        try:
            year = int(data["year"])
            seats = int(data["seats"])
            rate = float(data["daily_rate"].replace(",", "."))
            if not (1990 <= year <= 2100):
                raise ValueError
            if seats <= 0 or rate < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Ошибка",
                "Проверьте: год 1990–2100, мест > 0, цена ≥ 0"
            )
            return None
        return year, seats, rate

    def add(self):
        if self.is_client:
            messagebox.showinfo("Доступ ограничен", "Клиент не может добавлять автомобили")
            return
        data = ask_form(self, "Новый автомобиль", self.FIELDS)
        if not data:
            return
        vals = self._validate(data)
        if not vals:
            return
        year, seats, rate = vals

        conn = connect()
        try:
            conn.execute(
                """INSERT INTO cars(brand, model, year, plate_number, vin,
                                    car_class, transmission, seats,
                                    daily_rate, status)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (data["brand"], data["model"], year, data["plate_number"],
                 data["vin"], data["car_class"], data["transmission"],
                 seats, rate, data["status"]),
            )
            conn.commit()
        except sqlite3.IntegrityError as e:
            messagebox.showerror(
                "Ошибка",
                f"Нарушено ограничение уникальности (госномер или VIN)\nДетали: {e}"
            )
        finally:
            conn.close()
        self.refresh()

    def edit(self):
        if self.is_client:
            messagebox.showinfo("Доступ ограничен", "Клиент не может редактировать автомобили")
            return
        cid = self._selected_id()
        if not cid:
            return
        conn = connect()
        r = conn.execute("SELECT * FROM cars WHERE id=?", (cid,)).fetchone()
        conn.close()

        initial = {k: r[k] for k in (
            "brand", "model", "year", "plate_number", "vin",
            "car_class", "transmission", "seats", "daily_rate", "status"
        )}
        data = ask_form(self, "Редактирование автомобиля", self.FIELDS, initial)
        if not data:
            return
        vals = self._validate(data)
        if not vals:
            return
        year, seats, rate = vals

        conn = connect()
        try:
            conn.execute(
                """UPDATE cars
                      SET brand=?, model=?, year=?, plate_number=?, vin=?,
                          car_class=?, transmission=?, seats=?,
                          daily_rate=?, status=?
                    WHERE id=?""",
                (data["brand"], data["model"], year, data["plate_number"],
                 data["vin"], data["car_class"], data["transmission"],
                 seats, rate, data["status"], cid),
            )
            conn.commit()
        except sqlite3.IntegrityError as e:
            messagebox.showerror(
                "Ошибка",
                f"Нарушено ограничение уникальности (госномер или VIN)\nДетали: {e}"
            )
        finally:
            conn.close()
        self.refresh()

    def remove(self):
        if self.is_client:
            messagebox.showinfo("Доступ ограничен", "Клиент не может удалять автомобили")
            return
        cid = self._selected_id()
        if not cid:
            return
        if not messagebox.askyesno("Удаление", "Удалить выбранный автомобиль?"):
            return
        conn = connect()
        try:
            conn.execute("DELETE FROM cars WHERE id=?", (cid,))
            conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Ошибка",
                "По автомобилю есть аренды — удаление невозможно"
            )
        finally:
            conn.close()
        self.refresh()

    def book_selected(self):
        if not self.is_client:
            messagebox.showinfo("Внимание", "Оформление брони доступно клиенту")
            return
        cid = self._selected_id()
        if not cid:
            return

        conn = connect()
        r = conn.execute("SELECT status FROM cars WHERE id=?", (cid,)).fetchone()
        conn.close()

        if not r or r["status"] != "Свободен":
            messagebox.showwarning(
                "Недоступно", "Этот автомобиль сейчас нельзя забронировать"
            )
            return

        dlg = RentalDialog(self, app=self.app, preset_car_id=cid)
        if not dlg.result:
            return

        d = dlg.result
        conn = connect()
        try:
            conn.execute(
                """INSERT INTO rentals(client_id, car_id, booking_date,
                      start_date, end_date, days, status, total_price)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (d["client_id"], d["car_id"], d["booking_date"],
                 d["start_date"], d["end_date"], d["days"],
                 d["status"], d["total_price"]),
            )
            sync_car_status(conn, d["car_id"])
            conn.commit()
        finally:
            conn.close()

        self.refresh()
        messagebox.showinfo("Готово", "Автомобиль забронирован!")

class ClientsTab(ttk.Frame):
    FIELDS = [
        {"key": "last_name",        "label": "Фамилия",                     "kind": "entry"},
        {"key": "first_name",       "label": "Имя",                         "kind": "entry"},
        {"key": "middle_name",      "label": "Отчество",                    "kind": "entry"},
        {"key": "passport",         "label": "Паспорт",                     "kind": "entry"},
        {"key": "driver_license",   "label": "Вод. удостоверение",          "kind": "entry"},
        {"key": "license_category", "label": "Категория прав (B, B/C, ...)", "kind": "entry"},
        {"key": "phone",            "label": "Телефон",                     "kind": "entry"},
        {"key": "email",            "label": "E-mail",                      "kind": "entry"},
        {"key": "birth_date",       "label": "Дата рождения (ГГГГ-ММ-ДД)",  "kind": "entry"},
    ]

    def _on_double_click(self, _e):
        if self.tree.selection():
            self.edit()

    def __init__(self, master):
        super().__init__(master, padding=6)
        self._build()
        self.refresh()

    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))

        ttk.Button(bar, text="Добавить", style="Accent.TButton", command=self.add).pack(side="left", padx=3)
        ttk.Button(bar, text="Изменить", style="Secondary.TButton", command=self.edit).pack(side="left", padx=3)
        ttk.Button(bar, text="Удалить",  style="Danger.TButton", command=self.remove).pack(side="left", padx=3)
        ttk.Button(bar, text="Обновить", style="Secondary.TButton", command=self.refresh).pack(side="left", padx=3)

        cols = ["ID", "Фамилия", "Имя", "Отчество", "Паспорт",
                "Вод. уд.", "Кат.", "Телефон", "E-mail", "Дата рожд."]
        widths = [45, 110, 100, 110, 110, 90, 55, 130, 170, 95]

        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", self._on_double_click)

    def refresh(self):
        conn = connect()
        rows = conn.execute(
            """SELECT id, last_name, first_name, middle_name, passport,
                      driver_license, license_category, phone, email, birth_date
                 FROM clients
                ORDER BY last_name, first_name"""
        ).fetchall()
        conn.close()

        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", "end", values=(
                r["id"], r["last_name"], r["first_name"], r["middle_name"],
                r["passport"], r["driver_license"], r["license_category"],
                r["phone"], r["email"], r["birth_date"]
            ))

    def _selected_id(self):
        s = self.tree.selection()
        if not s:
            messagebox.showinfo("Внимание", "Выберите клиента")
            return None
        return int(self.tree.item(s[0], "values")[0])

    def _validate(self, data):
        if not data["last_name"] or not data["first_name"]:
            messagebox.showerror("Ошибка", "Фамилия и имя обязательны")
            return False
        if not data["passport"] or not data["driver_license"]:
            messagebox.showerror(
                "Ошибка",
                "Паспорт и водительское удостоверение обязательны"
            )
            return False

        bd = data.get("birth_date", "").strip()
        if bd:
            try:
                datetime.strptime(bd, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror(
                    "Ошибка",
                    "Дата рождения должна быть в формате ГГГГ-ММ-ДД"
                )
                return False
        return True

    def add(self):
        data = ask_form(self, "Новый клиент", self.FIELDS)
        if not data or not self._validate(data):
            return

        conn = connect()
        try:
            conn.execute(
                """INSERT INTO clients(last_name, first_name, middle_name,
                      passport, driver_license, license_category,
                      phone, email, birth_date)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (data["last_name"], data["first_name"], data["middle_name"],
                 data["passport"], data["driver_license"],
                 data["license_category"], data["phone"],
                 data["email"], data["birth_date"]),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Ошибка",
                "Клиент с таким паспортом или водительским удостоверением уже существует"
            )
        finally:
            conn.close()
        self.refresh()

    def edit(self):
        cid = self._selected_id()
        if not cid:
            return

        conn = connect()
        r = conn.execute("SELECT * FROM clients WHERE id=?", (cid,)).fetchone()
        conn.close()

        initial = {k: r[k] for k in (
            "last_name", "first_name", "middle_name", "passport",
            "driver_license", "license_category", "phone", "email",
            "birth_date"
        )}
        data = ask_form(self, "Редактирование клиента", self.FIELDS, initial)
        if not data or not self._validate(data):
            return

        conn = connect()
        try:
            conn.execute(
                """UPDATE clients
                      SET last_name=?, first_name=?, middle_name=?,
                          passport=?, driver_license=?, license_category=?,
                          phone=?, email=?, birth_date=?
                    WHERE id=?""",
                (data["last_name"], data["first_name"], data["middle_name"],
                 data["passport"], data["driver_license"],
                 data["license_category"], data["phone"],
                 data["email"], data["birth_date"], cid),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Ошибка",
                "Нарушено ограничение уникальности (паспорт или вод. удостоверение)"
            )
        finally:
            conn.close()
        self.refresh()

    def remove(self):
        cid = self._selected_id()
        if not cid:
            return
        if not messagebox.askyesno("Удаление", "Удалить выбранного клиента?"):
            return

        conn = connect()
        try:
            conn.execute("DELETE FROM clients WHERE id=?", (cid,))
            conn.commit()
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Ошибка",
                "У клиента есть аренды — удаление невозможно"
            )
        finally:
            conn.close()
        self.refresh()

RENTAL_STATUSES = ["Новая", "Подтверждена", "Оплачена", "Завершена", "Отменена"]
def sync_car_status(conn, car_id):
    car = conn.execute("SELECT status FROM cars WHERE id=?", (car_id,)).fetchone()
    if not car or car["status"] == "На обслуживании":
        return

    active = conn.execute(
        """SELECT COUNT(*) FROM rentals
            WHERE car_id=? AND status IN ('Новая','Подтверждена','Оплачена')""",
        (car_id,),
    ).fetchone()[0]

    new_status = "Арендован" if active > 0 else "Свободен"
    conn.execute("UPDATE cars SET status=? WHERE id=?", (new_status, car_id))

def export_rentals_csv(parent=None):
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT r.id,
                   c.last_name || ' ' || c.first_name,
                   ca.brand || ' ' || ca.model || ' (' || ca.plate_number || ')',
                   r.booking_date, r.start_date, r.end_date,
                   r.days, r.status, r.total_price
              FROM rentals r
              JOIN clients c  ON c.id  = r.client_id
              JOIN cars    ca ON ca.id = r.car_id
             ORDER BY r.id
            """
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        messagebox.showinfo("Экспорт", "Нет данных для экспорта", parent=parent)
        return

    # Всегда сохраняем рядом с main.py
    base_dir = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base_dir, "rentals_export.csv")

    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow([
                "ID", "Клиент", "Автомобиль", "Дата брони",
                "Начало", "Окончание", "Дней", "Статус", "Стоимость"
            ])
            for r in rows:
                writer.writerow(list(r))

        size = os.path.getsize(path)
        print(f"[EXPORT] {path} ({size} байт, строк: {len(rows)})")
        messagebox.showinfo(
            "Экспорт выполнен",
            f"Строк: {len(rows)}\nРазмер: {size} байт\nФайл:\n{path}",
            parent=parent,
        )
    except Exception as e:
        messagebox.showerror("Ошибка экспорта", str(e), parent=parent)

def ensure_client_profile(parent, app):
    """Если у пользователя-клиента нет client_id — создаём/привязываем карточку."""
    if app.client_id:
        return app.client_id

    dlg = FormDialog(
        parent,
        "Данные клиента для аренды",
        [
            {"key": "last_name",      "label": "Фамилия",            "kind": "entry"},
            {"key": "first_name",     "label": "Имя",                "kind": "entry"},
            {"key": "middle_name",    "label": "Отчество",           "kind": "entry"},
            {"key": "passport",       "label": "Паспорт",            "kind": "entry"},
            {"key": "driver_license", "label": "Вод. удостоверение", "kind": "entry"},
            {"key": "license_category","label": "Категория (B)",     "kind": "entry"},
            {"key": "phone",          "label": "Телефон",            "kind": "entry"},
            {"key": "email",          "label": "E-mail",             "kind": "entry"},
            {"key": "birth_date",     "label": "Дата рожд. (ГГГГ-ММ-ДД)", "kind": "entry"},
        ],
        initial={"first_name": app.username},
    )
    if not dlg or not dlg.get("last_name") or not dlg.get("passport"):
        return None

    conn = connect()
    try:
        cur = conn.execute(
            """INSERT INTO clients(last_name, first_name, middle_name, passport,
                   driver_license, license_category, phone, email, birth_date)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (dlg["last_name"], dlg["first_name"], dlg["middle_name"],
             dlg["passport"], dlg["driver_license"], dlg["license_category"],
             dlg["phone"], dlg["email"], dlg["birth_date"]),
        )
        cid = cur.lastrowid
        conn.execute("UPDATE users SET client_id=? WHERE login=?", (cid, app.username))
        conn.commit()
        app.client_id = cid
        return cid
    except sqlite3.IntegrityError:
        messagebox.showerror(
            "Ошибка", "Клиент с таким паспортом или ВУ уже существует", parent=parent
        )
        return None
    finally:
        conn.close()


class RentalDialog(tk.Toplevel):
    def __init__(self, master, initial=None, app=None, preset_car_id=None):
        super().__init__(master)
        self.title("Оформление аренды" if not initial else "Редактирование аренды")
        self.result = None
        initial = initial or {}
        self.app = app
        self.is_client = app is not None and app.role == "client"

        self.transient(master)
        self.grab_set()
        self.configure(bg=BG)

        conn = connect()

        if self.is_client:
            cid = ensure_client_profile(self, app)
            if not cid:
                conn.close()
                self.destroy()
                return
            self.client_row = conn.execute(
                "SELECT id, last_name, first_name, passport FROM clients WHERE id=?",
                (cid,),
            ).fetchone()
            self.clients = [(self.client_row["id"],
                             f'{self.client_row["last_name"]} {self.client_row["first_name"]} — {self.client_row["passport"]}')]
        else:
            self.clients = [
                (r["id"], f'{r["last_name"]} {r["first_name"]} — {r["passport"]}')
                for r in conn.execute(
                    "SELECT id, last_name, first_name, passport "
                    "FROM clients ORDER BY last_name, first_name"
                )
            ]

        self.cars = [
            (r["id"],
             f'{r["brand"]} {r["model"]} ({r["plate_number"]}) — '
             f'{r["daily_rate"]:.0f} ₽/сут [{r["status"]}]',
             r["daily_rate"], r["status"])
            for r in conn.execute(
                "SELECT id, brand, model, plate_number, daily_rate, status "
                "FROM cars ORDER BY brand, model"
            )
        ]
        conn.close()

        self.client_map = {t: i for i, t in self.clients}
        self.car_map = {t[1]: (t[0], t[2], t[3]) for t in self.cars}

        body = ttk.Frame(self, padding=10)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        if self.is_client:
            self.lbl_client = tk.Label(
                body,
                text=f'{self.clients[0][1]}',
                bg=BG, fg=TEXT, font=("Segoe UI", 10, "bold"),
            )
            self.cb_client = None
        else:
            self.lbl_client = None
            self.cb_client = ttk.Combobox(
                body, state="readonly", width=52,
                values=[c[1] for c in self.clients],
            )

        self.cb_car = ttk.Combobox(
            body, state="readonly", width=52, values=[c[1] for c in self.cars]
        )
        self.e_bdate = ttk.Entry(body, width=52)
        self.e_sdate = ttk.Entry(body, width=52)
        self.e_edate = ttk.Entry(body, width=52)
        self.e_days = ttk.Entry(body, width=52, state="readonly")
        self.cb_status = ttk.Combobox(
            body, state="readonly", width=52,
            values=["Новая"] if self.is_client else RENTAL_STATUSES,
        )
        self.e_total = ttk.Entry(body, width=52)

        rows = [
            ("Клиент", self.lbl_client if self.is_client else self.cb_client),
            ("Автомобиль", self.cb_car),
            ("Дата брони (ГГГГ-ММ-ДД)", self.e_bdate),
            ("Дата начала (ГГГГ-ММ-ДД)", self.e_sdate),
            ("Дата окончания (ГГГГ-ММ-ДД)", self.e_edate),
            ("Кол-во дней", self.e_days),
            ("Статус", self.cb_status),
            ("Итоговая стоимость, ₽", self.e_total),
        ]
        for i, (lab, w) in enumerate(rows):
            ttk.Label(body, text=lab).grid(row=i, column=0, sticky="w", padx=(0, 8), pady=3)
            w.grid(row=i, column=1, sticky="we", pady=3)

        today = date.today()
        tomorrow = today + timedelta(days=1)

        self.e_bdate.insert(0, initial.get("booking_date", today.isoformat()))
        self.e_sdate.insert(0, initial.get("start_date", today.isoformat()))
        self.e_edate.insert(0, initial.get("end_date", tomorrow.isoformat()))
        self.cb_status.set(initial.get("status", "Новая"))

        if not self.is_client and self.clients:
            idx = next((i for i, (cid, _) in enumerate(self.clients)
                        if cid == initial.get("client_id")), 0)
            self.cb_client.current(idx)

        if self.cars:
            target_car = preset_car_id or initial.get("car_id")
            idx = next((i for i, c in enumerate(self.cars)
                        if c[0] == target_car), 0)
            self.cb_car.current(idx)

        if initial.get("days") is not None:
            self.e_days.configure(state="normal")
            self.e_days.insert(0, str(initial["days"]))
            self.e_days.configure(state="readonly")
        if initial.get("total_price") is not None:
            self.e_total.insert(0, f'{initial["total_price"]:.2f}')
            if initial.get("days") is None:
                self.recalc()
        else:
            self.recalc()

        self.e_sdate.bind("<KeyRelease>", lambda e: self.recalc())
        self.e_edate.bind("<KeyRelease>", lambda e: self.recalc())
        self.cb_car.bind("<<ComboboxSelected>>", lambda e: self.recalc())

        btns = ttk.Frame(self, padding=(10, 0, 10, 10))
        btns.pack(fill="x")
        ttk.Button(btns, text="Сохранить", style="Accent.TButton",
                   command=self.on_ok).pack(side="right", padx=4)
        ttk.Button(btns, text="Отмена", style="Secondary.TButton",
                   command=self.destroy).pack(side="right")
        enable_dark_titlebar(self)
        self.wait_window(self)

    def recalc(self):
        car_text = self.cb_car.get()
        if not car_text:
            return
        _, rate, _ = self.car_map[car_text]
        try:
            start = datetime.strptime(self.e_sdate.get().strip(), "%Y-%m-%d").date()
            end = datetime.strptime(self.e_edate.get().strip(), "%Y-%m-%d").date()
            days = max((end - start).days, 1)
        except ValueError:
            days = 0

        self.e_days.configure(state="normal")
        self.e_days.delete(0, "end")
        if days:
            self.e_days.insert(0, str(days))
        self.e_days.configure(state="readonly")

        self.e_total.delete(0, "end")
        if days:
            self.e_total.insert(0, f"{rate * days:.2f}")

    def on_ok(self):
        if self.cb_car.get() == "":
            messagebox.showerror("Ошибка", "Выберите автомобиль", parent=self)
            return
        if not self.is_client and not self.cb_client.get():
            messagebox.showerror("Ошибка", "Выберите клиента", parent=self)
            return

        car_id, _, car_status = self.car_map[self.cb_car.get()]
        if car_status == "На обслуживании":
            messagebox.showerror(
                "Ошибка",
                "Автомобиль находится на обслуживании — аренда недоступна",
                parent=self,
            )
            return

        try:
            bdate = datetime.strptime(self.e_bdate.get().strip(), "%Y-%m-%d").date()
            sdate = datetime.strptime(self.e_sdate.get().strip(), "%Y-%m-%d").date()
            edate = datetime.strptime(self.e_edate.get().strip(), "%Y-%m-%d").date()
            if edate < sdate:
                raise ValueError("Дата окончания раньше даты начала")
            days = max((edate - sdate).days, 1)
            total = float(self.e_total.get().replace(",", "."))
            if total < 0:
                raise ValueError("Стоимость не может быть отрицательной")
        except ValueError as e:
            messagebox.showerror(
                "Ошибка",
                f"Проверьте даты (ГГГГ-ММ-ДД) и сумму.\n{e}",
                parent=self,
            )
            return

        if self.is_client:
            client_id = self.clients[0][0]
            status = "Новая"
        else:
            client_id = self.client_map[self.cb_client.get()]
            status = self.cb_status.get()

        self.result = {
            "client_id": client_id,
            "car_id": car_id,
            "booking_date": bdate.isoformat(),
            "start_date": sdate.isoformat(),
            "end_date": edate.isoformat(),
            "days": days,
            "status": status,
            "total_price": total,
        }
        self.destroy()


class RentalsTab(ttk.Frame):
    def _on_double_click(self, _e):
        if self.tree.selection():
            self.edit()
    def __init__(self, master, app=None):
        super().__init__(master, padding=6)
        self.app = app
        self.is_client = app is not None and app.role == "client"
        self._build()
        self.refresh()

    def _build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))

        ttk.Button(bar, text="Добавить", style="Accent.TButton", command=self.add).pack(side="left", padx=3)
        ttk.Button(bar, text="Изменить", style="Secondary.TButton", command=self.edit).pack(side="left", padx=3)
        ttk.Button(bar, text="Удалить",  style="Danger.TButton", command=self.remove).pack(side="left", padx=3)
        ttk.Button(bar, text="Обновить", style="Secondary.TButton", command=self.refresh).pack(side="left", padx=3)

        ttk.Label(bar, text="Статус:").pack(side="left", padx=(16, 2))
        self.filter = ttk.Combobox(
            bar, state="readonly", width=18,
            values=["Все"] + RENTAL_STATUSES
        )
        self.filter.set("Все")
        self.filter.pack(side="left")
        self.filter.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        cols = ["ID", "Клиент", "Автомобиль", "Дата брони", "Начало",
                "Окончание", "Дней", "Статус", "Стоимость, ₽"]
        widths = [45, 160, 200, 95, 95, 95, 50, 110, 110]

        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c, w in zip(cols, widths):
            self.tree.heading(c, text=c)
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True)
        if self.is_client:
            ttk.Button(bar, text="Заказать аренду", style="Accent.TButton",
                       command=self.add).pack(side="left", padx=3)
            ttk.Button(bar, text="Обновить", style="Secondary.TButton",
                       command=self.refresh).pack(side="left", padx=3)
        else:
            ttk.Button(bar, text="Добавить", style="Accent.TButton", command=self.add).pack(side="left", padx=3)
            ttk.Button(bar, text="Изменить", style="Secondary.TButton", command=self.edit).pack(side="left", padx=3)
            ttk.Button(bar, text="Удалить",  style="Danger.TButton", command=self.remove).pack(side="left", padx=3)
            ttk.Button(bar, text="Обновить", style="Secondary.TButton", command=self.refresh).pack(side="left", padx=3)

    def refresh(self):
        sql = """
            SELECT r.id,
                   c.last_name || ' ' || c.first_name AS client,
                   ca.brand || ' ' || ca.model || ' (' || ca.plate_number || ')' AS car,
                   r.booking_date, r.start_date, r.end_date,
                   r.days, r.status, r.total_price
              FROM rentals r
              JOIN clients c  ON c.id  = r.client_id
              JOIN cars   ca  ON ca.id = r.car_id
        """
        params = []

        if self.is_client:
            sql += " WHERE r.client_id = ?"
            params.append(self.app.client_id)
        elif self.filter.get() and self.filter.get() != "Все":
            sql += " WHERE r.status = ?"
            params.append(self.filter.get())

        sql += " ORDER BY r.id"

        conn = connect()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
        finally:
            conn.close()

        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", "end", values=(
                r["id"], r["client"], r["car"], r["booking_date"],
                r["start_date"], r["end_date"], r["days"],
                r["status"], f'{r["total_price"]:.0f}'
            ))

    def _selected_id(self):
        s = self.tree.selection()
        if not s:
            messagebox.showinfo("Внимание", "Выберите запись об аренде")
            return None
        return int(self.tree.item(s[0], "values")[0])

    def add(self):
        dlg = RentalDialog(self, app=self.app)
        if not dlg.result:
            return
        d = dlg.result

        conn = connect()
        conn.execute(
            """INSERT INTO rentals(client_id, car_id, booking_date,
                  start_date, end_date, days, status, total_price)
               VALUES(?,?,?,?,?,?,?,?)""",
            (d["client_id"], d["car_id"], d["booking_date"],
             d["start_date"], d["end_date"], d["days"],
             d["status"], d["total_price"]),
        )
        sync_car_status(conn, d["car_id"])
        conn.commit()
        conn.close()
        self.refresh()


    def edit(self):
        if self.is_client:
            messagebox.showinfo("Доступ ограничен", "Клиент не может изменять/удалять аренды")
            return
        rid = self._selected_id()
        if not rid:
            return

        conn = connect()
        r = conn.execute("SELECT * FROM rentals WHERE id=?", (rid,)).fetchone()
        conn.close()

        old_car_id = r["car_id"]

        initial = {k: r[k] for k in (
            "client_id", "car_id", "booking_date", "start_date",
            "end_date", "days", "status", "total_price"
        )}
        dlg = RentalDialog(self, initial)
        if not dlg.result:
            return
        d = dlg.result

        conn = connect()
        conn.execute(
            """UPDATE rentals
                  SET client_id=?, car_id=?, booking_date=?,
                      start_date=?, end_date=?, days=?, status=?,
                      total_price=?
                WHERE id=?""",
            (d["client_id"], d["car_id"], d["booking_date"],
             d["start_date"], d["end_date"], d["days"],
             d["status"], d["total_price"], rid),
        )
        sync_car_status(conn, old_car_id)
        sync_car_status(conn, d["car_id"])
        conn.commit()
        conn.close()
        self.refresh()

    def remove(self):
        if self.is_client:
            messagebox.showinfo("Доступ ограничен", "Клиент не может изменять/удалять аренды")
            return
        rid = self._selected_id()
        if not rid:
            return
        if not messagebox.askyesno("Удаление", "Удалить выбранную аренду?"):
            return

        conn = connect()
        row = conn.execute("SELECT car_id FROM rentals WHERE id=?", (rid,)).fetchone()
        car_id = row["car_id"] if row else None
        conn.execute("DELETE FROM rentals WHERE id=?", (rid,))
        if car_id:
            sync_car_status(conn, car_id)
        conn.commit()
        conn.close()
        self.refresh()

class App(tk.Tk):
    def __init__(self, username="", role="operator", client_id=None):
        super().__init__()
        self.username = username
        self.role = role
        self.client_id = client_id

        role_ru = "оператор" if role == "operator" else "клиент"
        self.title(f"BUNKO CAR — Аренда автомобилей ({role_ru})")
        self.minsize(980, 560)
        apply_bunko_theme(self)

        make_header(
            self,
            username=f"{username} ({role_ru})",
            on_logout=self._logout,
        )

        menubar = tk.Menu(self)
        service = tk.Menu(menubar, tearoff=0)
        service.add_command(
            label="Экспорт аренды в CSV...",
            command=lambda: export_rentals_csv(self),
        )
        menu_bar = tk.Frame(self, bg=HEADER_BG)
        menu_bar.pack(fill="x", side="top")

        service_btn = tk.Menubutton(
            menu_bar,
            text="Сервис ▾",
            bg=HEADER_BG,
            fg=TEXT,
            activebackground=CARD_BG,
            activeforeground=CRIMSON,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 10),
            padx=12,
            pady=4,
            cursor="hand2",
        )
        service_btn.pack(side="left", padx=(10, 0), pady=2)

        service_menu = tk.Menu(
            service_btn,
            tearoff=0,
            bg="#1B1B22",
            fg=TEXT,
            activebackground=CRIMSON,
            activeforeground="#FFFFFF",
            bd=1,
            relief="solid",
            font=("Segoe UI", 10),
        )
        service_menu.add_command(
            label="Экспорт аренды в CSV...",
            command=lambda: export_rentals_csv(self),
        )
        service_menu.add_separator()
        service_menu.add_command(
            label="О программе",
            command=self._show_about,
        )
        service_btn.configure(menu=service_menu)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(8, 4))

        self.dashboard = DashboardTab(self.nb, self)

        self.tabs = {
            "Дашборд": self.dashboard,
            "Автомобили": CarsTab(self.nb, self),
        }
        if self.role == "operator":
            self.tabs["Клиенты"] = ClientsTab(self.nb)
        self.tabs["Аренда"] = RentalsTab(self.nb, self)

        for name, tab in self.tabs.items():
            self.nb.add(tab, text=name)

        self.status_var = tk.StringVar(value="Готово")
        status = tk.Label(
            self,
            textvariable=self.status_var,
            bg=HEADER_BG,
            fg=MUTED,
            anchor="w",
            font=("Segoe UI", 9),
            padx=12,
            pady=4,
        )
        status.pack(fill="x", side="bottom")

        self.nb.bind("<<NotebookTabChanged>>", self._on_tab_change)
        self.update_status()
        self._center_window(1280, 720)
        enable_dark_titlebar(self)

    def select_tab(self, name):
        if name in self.tabs:
            self.nb.select(self.tabs[name])

    def _logout(self):
        if messagebox.askyesno("Выход", "Выйти из аккаунта?", parent=self):
            self.destroy()

    def _center_window(self, w, h):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        work_h = sh - 60
        x = max((sw - w) // 2, 0)
        y = max((work_h - h) // 2, 0)
        geo = f"{w}x{h}+{x}+{y}"
        self.geometry(geo)

    def _show_about(self):
        messagebox.showinfo(
            "О программе",
            "BUNKO CAR — информационная система аренды автомобилей\n\n"
            "Учебная практика УП.01, ПМ.01\n"
            "Специальность 09.02.07\n\n"
            f"Пользователь: {self.username or '—'}\n"
            f"Роль: {self.role}",
            parent=self,
        )

    def update_status(self):
        conn = connect()
        cars_total = conn.execute("SELECT COUNT(*) FROM cars").fetchone()[0]
        cars_free = conn.execute(
            "SELECT COUNT(*) FROM cars WHERE status='Свободен'"
        ).fetchone()[0]
        rentals_total = conn.execute("SELECT COUNT(*) FROM rentals").fetchone()[0]
        rentals_active = conn.execute(
            "SELECT COUNT(*) FROM rentals "
            "WHERE status IN ('Новая','Подтверждена','Оплачена')"
        ).fetchone()[0]

        if self.role == "operator":
            clients_total = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
        else:
            clients_total = "—"
        conn.close()

        self.status_var.set(
            f"BUNKO CAR  |  Пользователь: {self.username} ({self.role})  |  "
            f"Автомобилей: {cars_total} (свободно: {cars_free})  |  "
            f"Клиентов: {clients_total}  |  "
            f"Аренд: {rentals_total} (активных: {rentals_active})"
        )

    def _on_tab_change(self, _e):
        tab = self.nametowidget(self.nb.select())
        if hasattr(tab, "refresh"):
            tab.refresh()
        self.update_status()

if __name__ == "__main__":
    init_db()

    auth = AuthWindow()
    auth.mainloop()

    if not auth.authorized:
        raise SystemExit

    app = App(
        auth.current_user,
        role=getattr(auth, "current_role", "operator"),
        client_id=getattr(auth, "current_client_id", None),
    )
    app.mainloop()