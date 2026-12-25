import hashlib
import secrets
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from database import connect
from theme import (
    BG, CARD_BG, CRIMSON, CRIMSON_HOVER, HEADER_BG, MUTED, TEXT,
    BRAND_LEFT, BRAND_RIGHT,
    apply_bunko_theme, build_brand, heading_font, enable_dark_titlebar,
)

def make_hash(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def authenticate(login: str, password: str):
    """Возвращает (True, сообщение, user_dict) или (False, причина, None)."""
    conn = connect()
    row = conn.execute(
        """SELECT id, login, password_hash, salt, role, client_id
             FROM users WHERE login = ?""",
        (login,),
    ).fetchone()
    conn.close()

    if not row:
        return False, "Пользователь не найден в БД", None

    calc_hash = make_hash(password, row["salt"])
    if calc_hash != row["password_hash"]:
        return False, "Неверный пароль", None

    user = {
        "id": row["id"],
        "login": row["login"],
        "role": row["role"] or "operator",
        "client_id": row["client_id"],
    }
    return True, "Успешная авторизация", user


def check_login(login: str, password: str):
    ok, msg, _ = authenticate(login, password)
    return ok, msg


def register_user(login: str, password: str, role: str = "client"):
    if not login or not password:
        return False, "Логин и пароль не могут быть пустыми"
    if len(password) < 6:
        return False, "Пароль должен быть не короче 6 символов"
    if role not in ("operator", "client"):
        role = "client"

    salt = secrets.token_hex(16)
    pwd_hash = make_hash(password, salt)
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = connect()
    try:
        conn.execute(
            """INSERT INTO users(login, password_hash, salt, created_at, role)
               VALUES(?,?,?,?,?)""",
            (login, pwd_hash, salt, created_at, role),
        )
        conn.commit()
        return True, "Пользователь успешно зарегистрирован"
    except sqlite3.IntegrityError:
        return False, "Пользователь с таким логином уже существует"
    finally:
        conn.close()

def _dark_entry(parent, width=36, show=None):
    return tk.Entry(
        parent,
        width=width,
        show=show or "",
        bg="#101014",
        fg=TEXT,
        insertbackground=TEXT,
        relief="flat",
        highlightthickness=1,
        highlightbackground="#2E2E38",
        highlightcolor=CRIMSON,
        font=("Segoe UI", 10),
        bd=0,
    )

class RegisterWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Регистрация — BUNKO CAR")
        self.resizable(False, False)
        self.configure(bg=BG)
        self.transient(master)
        self.grab_set()
        apply_bunko_theme(self)

        card = tk.Frame(
            self, bg=CARD_BG, padx=26, pady=22,
            highlightthickness=1, highlightbackground="#2B2B35",
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        tk.Label(
            card, text="Регистрация", bg=CARD_BG, fg="#FFFFFF",
            font=heading_font(self, 16),
        ).pack(anchor="w", pady=(0, 14))

        tk.Label(card, text="Логин:", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w")
        self.e_login = _dark_entry(card, width=32)
        self.e_login.pack(fill="x", pady=(4, 10))

        tk.Label(card, text="Пароль:", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w")
        self.e_pass = _dark_entry(card, width=32, show="*")
        self.e_pass.pack(fill="x", pady=(4, 10))

        tk.Label(card, text="Повторите пароль:", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w")
        self.e_pass2 = _dark_entry(card, width=32, show="*")
        self.e_pass2.pack(fill="x", pady=(4, 14))

        tk.Label(card, text="Роль:", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w")
        self.cb_role = ttk.Combobox(
            card, state="readonly",
            values=["Клиент (только аренда)", "Оператор (полный доступ)"],
        )
        self.cb_role.current(0)
        self.cb_role.pack(fill="x", pady=(4, 14))

        btns = tk.Frame(card, bg=CARD_BG)
        btns.pack(fill="x")
        ttk.Button(btns, text="Зарегистрировать", style="Accent.TButton",
                   command=self.on_register).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="Отмена", style="Secondary.TButton",
                   command=self.destroy).pack(side="left")
        self.after(50, lambda: enable_dark_titlebar(self))

    def on_register(self):
        login = self.e_login.get().strip()
        p1 = self.e_pass.get()
        p2 = self.e_pass2.get()

        if p1 != p2:
            messagebox.showerror("Ошибка", "Пароли не совпадают", parent=self)
            return

        role = "operator" if self.cb_role.current() == 1 else "client"
        ok, msg = register_user(login, p1, role)

        if ok:
            messagebox.showinfo("Успех", msg, parent=self)
            self.destroy()
        else:
            messagebox.showerror("Ошибка", msg, parent=self)


class AuthWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BUNKO CAR — Вход в систему")
        self.resizable(False, False)
        apply_bunko_theme(self)

        self.authorized = False
        self.current_user = None
        self.current_role = "operator"
        self.current_client_id = None

        # Шапка
        header = tk.Frame(self, bg=HEADER_BG, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=HEADER_BG)
        left.pack(side="left", padx=18)
        build_brand(left, HEADER_BG, size=18).pack(side="left")

        tk.Frame(self, bg=CRIMSON, height=2).pack(fill="x")

        # Карточка входа
        card = tk.Frame(
            self, bg=CARD_BG, padx=32, pady=26,
            highlightthickness=1, highlightbackground="#2B2B35",
        )
        card.pack(fill="x", padx=32, pady=28)

        tk.Label(
            card, text="Вход в систему", bg=CARD_BG, fg="#FFFFFF",
            font=heading_font(self, 16),
        ).pack(anchor="w", pady=(0, 16))

        tk.Label(card, text="Имя пользователя:", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w")
        self.e_login = _dark_entry(card, width=38)
        self.e_login.pack(fill="x", pady=(4, 12))

        tk.Label(card, text="Пароль:", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(anchor="w")
        self.e_pass = _dark_entry(card, width=38, show="*")
        self.e_pass.pack(fill="x", pady=(4, 16))

        ttk.Button(
            card, text="Войти", style="Accent.TButton",
            command=self.on_login,
        ).pack(anchor="w")

        bottom = tk.Frame(card, bg=CARD_BG)
        bottom.pack(anchor="w", pady=(16, 0))
        tk.Label(bottom, text="Нет аккаунта? ", bg=CARD_BG, fg=TEXT,
                 font=("Segoe UI", 10)).pack(side="left")
        link = tk.Label(
            bottom, text="Зарегистрироваться", bg=CARD_BG, fg=CRIMSON,
            font=("Segoe UI", 10, "bold"), cursor="hand2",
        )
        link.pack(side="left")
        link.bind("<Button-1>", lambda e: self.on_register())

        self.e_login.focus()
        self.bind("<Return>", lambda e: self.on_login())
        self._center_window(720, 430)
        enable_dark_titlebar(self)

    def _center_window(self, w, h):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x = max((sw - w) // 2, 0)
        y = max((sh - h) // 2, 0)
        self.geometry(f"{w}x{h}+{x}+{y}")
        enable_dark_titlebar(self)

    def on_login(self):
        login = self.e_login.get().strip()
        password = self.e_pass.get()
        if not login or not password:
            messagebox.showwarning("Внимание", "Введите логин и пароль", parent=self)
            return

        ok, msg, user = authenticate(login, password)
        if ok:
            self.authorized = True
            self.current_user = user["login"]
            self.current_role = user["role"]
            self.current_client_id = user["client_id"]
            self.destroy()
        else:
            if msg == "Пользователь не найден в БД":
                if messagebox.askyesno(
                    "Пользователь не найден",
                    "Пользователь не заведён в БД.\nОткрыть форму регистрации?",
                    parent=self,
                ):
                    self.on_register()
            else:
                messagebox.showerror("Ошибка авторизации", msg, parent=self)

    def on_register(self):
        RegisterWindow(self)


if __name__ == "__main__":
    app = AuthWindow()
    app.mainloop()
    if app.authorized:
        print(f"[i] Вход выполнен: {app.current_user}")
    else:
        print("[i] Окно закрыто без входа.")