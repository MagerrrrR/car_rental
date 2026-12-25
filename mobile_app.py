import ctypes
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

from auth import check_login, register_user
from database import connect, init_db

try:
    getattr(ctypes.windll.shcore, "SetProcessDpiAwareness")(1)
except (AttributeError, OSError):
    try:
        getattr(ctypes.windll.user32, "SetProcessDPIAware")()
    except (AttributeError, OSError):
        pass


BG = "#0E0E11"
CARD_BG = "#1B1B22"
PRIMARY = "#D91E2A"
PRIMARY_DARK = "#F02B39"
TEXT = "#F5F5F7"
MUTED = "#8E909B"
GREEN = "#22C55E"
ORANGE = "#F59E0B"
RED = "#DC2626"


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


class MobileApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Аренда авто — Мобильный клиент")
        self.resizable(False, False)
        self.configure(bg=BG)

        self.current_user = None
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)

        self._center_window(390, 760)
        self.show_login()

    def _center_window(self, w, h):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max((sw - w) // 2, 0)
        y = max((sh - h) // 2, 0)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    def show_login(self):
        self._clear()
        self.current_user = None
        LoginView(self.container, self).pack(fill="both", expand=True)

    def show_main(self, username):
        self._clear()
        self.current_user = username
        MainShell(self.container, self).pack(fill="both", expand=True)

class LoginView(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app

        header = tk.Frame(self, bg=PRIMARY, height=190)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="🚗", font=("Segoe UI Emoji", 34), bg=PRIMARY, fg="white").pack(pady=(32, 0))
        tk.Label(header, text="BUNKO CAR", font=("Segoe UI", 18, "bold"),
                 bg=PRIMARY, fg="white").pack()

        card = tk.Frame(self, bg=CARD_BG, padx=18, pady=18)
        card.pack(fill="x", padx=20, pady=(24, 0))

        tk.Label(card, text="Вход в аккаунт", font=("Segoe UI", 13, "bold"),
                 bg=CARD_BG, fg=TEXT).pack(anchor="w", pady=(0, 10))

        tk.Label(card, text="Логин", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED).pack(anchor="w")
        self.e_login = ttk.Entry(card, font=("Segoe UI", 11))
        self.e_login.pack(fill="x", pady=(2, 10))
        self.e_login.insert(0, "admin")

        tk.Label(card, text="Пароль", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED).pack(anchor="w")
        self.e_pass = ttk.Entry(card, show="*", font=("Segoe UI", 11))
        self.e_pass.pack(fill="x", pady=(2, 14))
        self.e_pass.insert(0, "123456")

        tk.Button(
            card, text="Войти", bg=PRIMARY, fg="white",
            activebackground=PRIMARY_DARK, activeforeground="white",
            relief="flat", font=("Segoe UI", 11, "bold"), pady=8, cursor="hand2",
            command=self.do_login,
        ).pack(fill="x")

        tk.Button(
            self, text="Зарегистрировать новый аккаунт", bg=BG, fg=PRIMARY,
            activebackground=BG, activeforeground=PRIMARY_DARK,
            relief="flat", font=("Segoe UI", 10), cursor="hand2",
            command=self.do_register,
        ).pack(pady=14)

        tk.Label(
            self, text="Демо-доступ: admin / 123456\nИли зарегистрируйте свой логин",
            font=("Segoe UI", 9), bg=BG, fg=MUTED, justify="center",
        ).pack(side="bottom", pady=20)

    def do_login(self):
        login = self.e_login.get().strip()
        pwd = self.e_pass.get()
        if not login or not pwd:
            messagebox.showwarning("Внимание", "Введите логин и пароль")
            return
        ok, msg = check_login(login, pwd)
        if ok:
            self.app.show_main(login)
        else:
            messagebox.showerror("Ошибка", msg)

    def do_register(self):
        win = tk.Toplevel(self)
        win.title("Регистрация")
        win.geometry("320x230")
        win.resizable(False, False)
        win.transient(self.app)
        win.grab_set()

        f = tk.Frame(win, bg=CARD_BG, padx=16, pady=14)
        f.pack(fill="both", expand=True)

        tk.Label(f, text="Логин:", bg=CARD_BG, fg=TEXT).pack(anchor="w")
        e_l = ttk.Entry(f)
        e_l.pack(fill="x", pady=(2, 8))

        tk.Label(f, text="Пароль:", bg=CARD_BG, fg=TEXT).pack(anchor="w")
        e_p1 = ttk.Entry(f, show="*")
        e_p1.pack(fill="x", pady=(2, 8))

        tk.Label(f, text="Повтор пароля:", bg=CARD_BG, fg=TEXT).pack(anchor="w")
        e_p2 = ttk.Entry(f, show="*")
        e_p2.pack(fill="x", pady=(2, 10))

        def submit():
            l, p1, p2 = e_l.get().strip(), e_p1.get(), e_p2.get()
            if p1 != p2:
                messagebox.showerror("Ошибка", "Пароли не совпадают", parent=win)
                return
            ok, msg = register_user(l, p1)
            if ok:
                messagebox.showinfo("Успех", msg, parent=win)
                self.e_login.delete(0, "end")
                self.e_login.insert(0, l)
                win.destroy()
            else:
                messagebox.showerror("Ошибка", msg, parent=win)

        tk.Button(f, text="Зарегистрировать", bg=PRIMARY, fg="white",
                  relief="flat", command=submit).pack(fill="x")


class MainShell(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app

        self.header = tk.Frame(self, bg=PRIMARY, height=54)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        self.lbl_title = tk.Label(self.header, text="Каталог", bg=PRIMARY, fg="white",
                                  font=("Segoe UI", 13, "bold"))
        self.lbl_title.pack(side="left", padx=16)

        self.content = tk.Frame(self, bg=BG)
        self.content.pack(fill="both", expand=True)

        nav = tk.Frame(self, bg=CARD_BG, height=58, highlightthickness=1,
                       highlightbackground="#E2E8F0")
        nav.pack(fill="x", side="bottom")
        nav.pack_propagate(False)

        self.nav_buttons = {}
        items = [
            ("catalog", "🚗  Каталог", self.open_catalog),
            ("rentals", "📋  Аренды", self.open_rentals),
            ("profile", "👤  Профиль", self.open_profile),
        ]
        for key, text, cmd in items:
            b = tk.Button(
                nav, text=text, bg=CARD_BG, fg=MUTED,
                activebackground=CARD_BG, activeforeground=PRIMARY,
                relief="flat", font=("Segoe UI", 10), cursor="hand2",
                command=cmd,
            )
            b.pack(side="left", expand=True, fill="both")
            self.nav_buttons[key] = b

        self.open_catalog()

    def _set_active_nav(self, key):
        for k, b in self.nav_buttons.items():
            b.configure(fg=PRIMARY if k == key else MUTED,
                        font=("Segoe UI", 10, "bold" if k == key else "normal"))

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def open_catalog(self):
        self.lbl_title.configure(text="Каталог автомобилей")
        self._set_active_nav("catalog")
        self._clear_content()
        CatalogView(self.content, self.app).pack(fill="both", expand=True)

    def open_rentals(self):
        self.lbl_title.configure(text="Мои аренды")
        self._set_active_nav("rentals")
        self._clear_content()
        MyRentalsView(self.content, self.app).pack(fill="both", expand=True)

    def open_profile(self):
        self.lbl_title.configure(text="Профиль")
        self._set_active_nav("profile")
        self._clear_content()
        ProfileView(self.content, self.app).pack(fill="both", expand=True)


class CatalogView(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app

        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=BG)

        self.inner.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.create_window((0, 0), window=self.inner, anchor="nw", width=374)
        self.canvas.configure(yscrollcommand=scroll.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.load_cars()

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def load_cars(self):
        for w in self.inner.winfo_children():
            w.destroy()

        conn = connect()
        cars = conn.execute("SELECT * FROM cars ORDER BY id").fetchall()
        conn.close()

        if not cars:
            tk.Label(self.inner, text="Нет автомобилей в БД", bg=BG, fg=MUTED).pack(pady=30)
            return

        for c in cars:
            CarCard(self.inner, self.app, c).pack(fill="x", padx=10, pady=6)


class CarCard(tk.Frame):
    def __init__(self, master, app, car):
        super().__init__(master, bg=CARD_BG, padx=12, pady=10,
                         highlightthickness=1, highlightbackground="#E2E8F0")
        self.app = app
        self.car = car

        top = tk.Frame(self, bg=CARD_BG)
        top.pack(fill="x")

        tk.Label(top, text=f'{car["brand"]} {car["model"]}',
                 bg=CARD_BG, fg=TEXT, font=("Segoe UI", 12, "bold")).pack(side="left")
        tk.Label(top, text=f'{car["year"]}', bg=CARD_BG, fg=MUTED,
                 font=("Segoe UI", 10)).pack(side="right")

        info = f'{car["car_class"]} • {car["transmission"]} • {car["seats"]} мест • {car["plate_number"]}'
        tk.Label(self, text=info, bg=CARD_BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 6))

        bottom = tk.Frame(self, bg=CARD_BG)
        bottom.pack(fill="x")

        tk.Label(bottom, text=f'{car["daily_rate"]:.0f} ₽ / сутки',
                 bg=CARD_BG, fg=PRIMARY, font=("Segoe UI", 11, "bold")).pack(side="left")

        status = car["status"]
        color = GREEN if status == "Свободен" else (ORANGE if status == "Арендован" else RED)
        tk.Label(bottom, text=status, bg=CARD_BG, fg=color,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=10)

        if status == "Свободен":
            tk.Button(
                bottom, text="Забронировать", bg=PRIMARY, fg="white",
                relief="flat", font=("Segoe UI", 9, "bold"), padx=8, pady=3,
                cursor="hand2", command=self.open_booking,
            ).pack(side="right")
        else:
            tk.Label(bottom, text="Недоступно", bg=CARD_BG, fg=MUTED,
                     font=("Segoe UI", 9)).pack(side="right")

    def open_booking(self):
        BookingView(self.app, self.car["id"])


class BookingView(tk.Toplevel):
    def __init__(self, app, car_id):
        super().__init__(app)
        self.app = app
        self.car_id = car_id
        self.title("Оформление аренды")
        self.geometry("360x520")
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()
        self.configure(bg=BG)

        conn = connect()
        self.car = conn.execute("SELECT * FROM cars WHERE id=?", (car_id,)).fetchone()
        self.clients = conn.execute(
            "SELECT id, last_name, first_name, passport FROM clients ORDER BY last_name"
        ).fetchall()
        conn.close()

        body = tk.Frame(self, bg=BG, padx=16, pady=14)
        body.pack(fill="both", expand=True)

        tk.Label(body, text=f'{self.car["brand"]} {self.car["model"]}',
                 bg=BG, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(body, text=f'{self.car["daily_rate"]:.0f} ₽/сутки • {self.car["plate_number"]}',
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 12))

        tk.Label(body, text="Клиент", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.client_values = [
            f'{r["last_name"]} {r["first_name"]} ({r["passport"]})' for r in self.clients
        ]
        self.cb_client = ttk.Combobox(body, values=self.client_values, state="readonly")
        self.cb_client.pack(fill="x", pady=(2, 10))
        if self.client_values:
            self.cb_client.current(0)
        else:
            messagebox.showwarning(
                "Нет клиентов",
                "В БД нет клиентов. Добавьте клиента в десктопном приложении.",
                parent=self,
            )

        today = date.today()
        tomorrow = today + timedelta(days=1)

        tk.Label(body, text="Дата начала (ГГГГ-ММ-ДД)", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.e_start = ttk.Entry(body)
        self.e_start.insert(0, today.isoformat())
        self.e_start.pack(fill="x", pady=(2, 10))

        tk.Label(body, text="Дата окончания (ГГГГ-ММ-ДД)", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.e_end = ttk.Entry(body)
        self.e_end.insert(0, tomorrow.isoformat())
        self.e_end.pack(fill="x", pady=(2, 8))

        quick = tk.Frame(body, bg=BG)
        quick.pack(fill="x", pady=(0, 12))
        for days in (1, 3, 7):
            tk.Button(
                quick, text=f"+{days} дн.", bg="#E2E8F0", fg=TEXT,
                relief="flat", font=("Segoe UI", 8),
                command=lambda d=days: self.set_duration(d),
            ).pack(side="left", padx=(0, 6))

        self.lbl_calc = tk.Label(body, text="", bg=BG, fg=PRIMARY,
                                 font=("Segoe UI", 12, "bold"))
        self.lbl_calc.pack(anchor="w", pady=(0, 10))

        self.e_start.bind("<KeyRelease>", lambda e: self.recalc())
        self.e_end.bind("<KeyRelease>", lambda e: self.recalc())
        self.recalc()

        tk.Button(
            body, text="Подтвердить аренду", bg=PRIMARY, fg="white",
            relief="flat", font=("Segoe UI", 11, "bold"), pady=8, cursor="hand2",
            command=self.confirm,
        ).pack(fill="x", side="bottom", pady=(10, 0))

    def set_duration(self, days):
        try:
            start = datetime.strptime(self.e_start.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            start = date.today()
            self.e_start.delete(0, "end")
            self.e_start.insert(0, start.isoformat())
        end = start + timedelta(days=days)
        self.e_end.delete(0, "end")
        self.e_end.insert(0, end.isoformat())
        self.recalc()

    def recalc(self):
        try:
            s = datetime.strptime(self.e_start.get().strip(), "%Y-%m-%d").date()
            e = datetime.strptime(self.e_end.get().strip(), "%Y-%m-%d").date()
            days = max((e - s).days, 1)
            total = days * self.car["daily_rate"]
            self.lbl_calc.configure(text=f"Дней: {days}  •  Итого: {total:.0f} ₽")
        except ValueError:
            self.lbl_calc.configure(text="Проверьте формат дат")

    def confirm(self):
        if not self.cb_client.get():
            messagebox.showerror("Ошибка", "Выберите клиента", parent=self)
            return
        try:
            s = datetime.strptime(self.e_start.get().strip(), "%Y-%m-%d").date()
            e = datetime.strptime(self.e_end.get().strip(), "%Y-%m-%d").date()
            if e < s:
                raise ValueError("Дата окончания раньше начала")
            days = max((e - s).days, 1)
            total = days * self.car["daily_rate"]
        except ValueError as ex:
            messagebox.showerror("Ошибка", f"Проверьте даты:\n{ex}", parent=self)
            return

        client_id = self.clients[self.cb_client.current()]["id"]

        conn = connect()
        conn.execute(
            """INSERT INTO rentals(client_id, car_id, booking_date,
                  start_date, end_date, days, status, total_price)
               VALUES(?,?,?,?,?,?,?,?)""",
            (client_id, self.car_id, date.today().isoformat(),
             s.isoformat(), e.isoformat(), days, "Новая", total),
        )
        sync_car_status(conn, self.car_id)
        conn.commit()
        conn.close()

        messagebox.showinfo("Готово", "Аренда оформлена!", parent=self)
        self.destroy()
        self.app.nametowidget(self.app.winfo_children()[0].winfo_children()[0].winfo_children()[0]) if False else None
        for child in self.app.winfo_children():
            if isinstance(child, tk.Frame):
                for shell in child.winfo_children():
                    if isinstance(shell, MainShell):
                        shell.open_catalog()


class MyRentalsView(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app

        canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=BG)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw", width=374)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        conn = connect()
        rows = conn.execute(
            """SELECT r.id, ca.brand || ' ' || ca.model AS car_name,
                      ca.plate_number, r.start_date, r.end_date, r.days,
                      r.status, r.total_price
                 FROM rentals r
                 JOIN cars ca ON ca.id = r.car_id
                ORDER BY r.id DESC"""
        ).fetchall()
        conn.close()

        if not rows:
            tk.Label(inner, text="Аренд пока нет", bg=BG, fg=MUTED).pack(pady=40)
            return

        for r in rows:
            card = tk.Frame(inner, bg=CARD_BG, padx=12, pady=10,
                            highlightthickness=1, highlightbackground="#E2E8F0")
            card.pack(fill="x", padx=10, pady=6)

            tk.Label(card, text=r["car_name"], bg=CARD_BG, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(card, text=f'{r["plate_number"]}  •  {r["start_date"]} — {r["end_date"]}',
                     bg=CARD_BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 4))

            bottom = tk.Frame(card, bg=CARD_BG)
            bottom.pack(fill="x")
            tk.Label(bottom, text=f'{r["days"]} дн. • {r["total_price"]:.0f} ₽',
                     bg=CARD_BG, fg=PRIMARY, font=("Segoe UI", 10, "bold")).pack(side="left")
            tk.Label(bottom, text=r["status"], bg=CARD_BG, fg=GREEN,
                     font=("Segoe UI", 9, "bold")).pack(side="right")


class ProfileView(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app

        card = tk.Frame(self, bg=CARD_BG, padx=16, pady=16)
        card.pack(fill="x", padx=16, pady=16)

        tk.Label(card, text="👤", font=("Segoe UI Emoji", 30), bg=CARD_BG).pack()
        tk.Label(card, text=app.current_user, bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(pady=(4, 2))
        tk.Label(card, text="Клиент мобильного приложения", bg=CARD_BG,
                 fg=MUTED, font=("Segoe UI", 9)).pack()

        info = tk.Frame(self, bg=CARD_BG, padx=16, pady=14)
        info.pack(fill="x", padx=16)

        conn = connect()
        cars_cnt = conn.execute("SELECT COUNT(*) FROM cars").fetchone()[0]
        free_cnt = conn.execute("SELECT COUNT(*) FROM cars WHERE status='Свободен'").fetchone()[0]
        rentals_cnt = conn.execute("SELECT COUNT(*) FROM rentals").fetchone()[0]
        conn.close()

        for label, val in [
            ("Всего автомобилей", cars_cnt),
            ("Свободно сейчас", free_cnt),
            ("Всего аренд", rentals_cnt),
        ]:
            row = tk.Frame(info, bg=CARD_BG)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label, bg=CARD_BG, fg=MUTED, font=("Segoe UI", 10)).pack(side="left")
            tk.Label(row, text=str(val), bg=CARD_BG, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(side="right")

        tk.Button(
            self, text="Выйти из аккаунта", bg=RED, fg="white",
            relief="flat", font=("Segoe UI", 10, "bold"), pady=8, cursor="hand2",
            command=app.show_login,
        ).pack(fill="x", padx=16, pady=20)


if __name__ == "__main__":
    init_db()
    MobileApp().mainloop()