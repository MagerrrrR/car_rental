import sqlite3

DB_NAME = "car_rental.db"



SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'operator'
                  CHECK(role IN ('operator','client')),
    client_id     INTEGER REFERENCES clients(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS clients(
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    last_name        TEXT NOT NULL,
    first_name       TEXT NOT NULL,
    middle_name      TEXT,
    passport         TEXT NOT NULL UNIQUE,
    driver_license   TEXT NOT NULL UNIQUE,
    license_category TEXT,
    phone            TEXT,
    email            TEXT,
    birth_date       TEXT
);

CREATE TABLE IF NOT EXISTS cars(
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    brand         TEXT NOT NULL,
    model         TEXT NOT NULL,
    year          INTEGER NOT NULL CHECK(year BETWEEN 1990 AND 2100),
    plate_number  TEXT NOT NULL UNIQUE,
    vin           TEXT NOT NULL UNIQUE,
    car_class     TEXT NOT NULL
                  CHECK(car_class IN ('Эконом','Комфорт','Бизнес','SUV')),
    transmission  TEXT NOT NULL
                  CHECK(transmission IN ('АКПП','МКПП')),
    seats         INTEGER NOT NULL CHECK(seats > 0),
    daily_rate    REAL NOT NULL CHECK(daily_rate >= 0),
    status        TEXT NOT NULL DEFAULT 'Свободен'
                  CHECK(status IN ('Свободен','Арендован','На обслуживании'))
);

CREATE TABLE IF NOT EXISTS rentals(
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id    INTEGER NOT NULL REFERENCES clients(id) ON DELETE RESTRICT,
    car_id       INTEGER NOT NULL REFERENCES cars(id)   ON DELETE RESTRICT,
    booking_date TEXT NOT NULL,
    start_date   TEXT NOT NULL,
    end_date     TEXT NOT NULL,
    days         INTEGER NOT NULL CHECK(days > 0),
    status       TEXT NOT NULL DEFAULT 'Новая'
                 CHECK(status IN ('Новая','Подтверждена','Оплачена',
                                  'Завершена','Отменена')),
    total_price  REAL NOT NULL CHECK(total_price >= 0),
    CHECK(end_date >= start_date)
);
"""


def connect():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = connect()
    cur = conn.cursor()
    cur.executescript(SCHEMA)
    migrate_db(cur)

    if cur.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 0:
        seed(cur)
        print(f"[i] БД '{DB_NAME}' создана и заполнена демо-данными.")
    else:
        print(f"[i] БД '{DB_NAME}' уже существует, данные сохранены.")

    ensure_demo_users(cur)
    conn.commit()
    conn.close()


def migrate_db(cur):
    """Добавляет новые колонки role и client_id в существующую таблицу users."""
    cols = [r[1] for r in cur.execute("PRAGMA table_info(users)").fetchall()]
    if "role" not in cols:
        cur.execute(
            "ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'operator'"
        )
    if "client_id" not in cols:
        cur.execute(
            "ALTER TABLE users ADD COLUMN client_id INTEGER REFERENCES clients(id)"
        )


def ensure_demo_users(cur):
    """Создаёт демо-пользователя client / client123 с привязкой к клиенту."""
    import hashlib
    import secrets
    from datetime import datetime

    row = cur.execute("SELECT id FROM users WHERE login='client'").fetchone()
    if row:
        return

    c = cur.execute(
        "SELECT id FROM clients WHERE passport=?", ("4510 000001",)
    ).fetchone()
    if c:
        client_id = c[0]
    else:
        cur.execute(
            """INSERT INTO clients(last_name, first_name, middle_name, passport,
                   driver_license, license_category, phone, email, birth_date)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            ("Новиков", "Иван", "Петрович", "4510 000001",
             "77 000001", "B", "+7 905 000-00-01",
             "client@bunko.car", "1994-06-15"),
        )
        client_id = cur.lastrowid

    salt = secrets.token_hex(16)
    pwd_hash = hashlib.sha256((salt + "client123").encode("utf-8")).hexdigest()
    cur.execute(
        """INSERT INTO users(login, password_hash, salt, created_at, role, client_id)
           VALUES(?,?,?,?,?,?)""",
        ("client", pwd_hash, salt,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
         "client", client_id),
    )
    print("[i] Создан демо-пользователь: client / client123 (роль: client)")



    if cur.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 0:
        seed(cur)
        print(f"[i] БД '{DB_NAME}' создана и заполнена демо-данными.")
    else:
        print(f"[i] БД '{DB_NAME}' уже существует, данные сохранены.")


def seed(cur):
    cur.executemany(
        """INSERT INTO clients(last_name, first_name, middle_name, passport,
                               driver_license, license_category, phone,
                               email, birth_date)
           VALUES(?,?,?,?,?,?,?,?,?)""",
        [
            ("Иванов", "Пётр", "Сергеевич", "4501 111222",
             "77 123456", "B", "+7 901 111-11-11",
             "ivanov@mail.ru", "1988-03-15"),
            ("Сидорова", "Анна", "Викторовна", "4502 333444",
             "77 654321", "B", "+7 902 222-22-22",
             "sidorova@mail.ru", "1992-07-22"),
            ("Козлов", "Дмитрий", "Андреевич", "4503 555666",
             "77 777888", "B,C", "+7 903 333-33-33",
             "kozlov@mail.ru", "1980-11-05"),
        ]
    )

    cur.executemany(
        """INSERT INTO cars(brand, model, year, plate_number, vin,
                            car_class, transmission, seats, daily_rate, status)
           VALUES(?,?,?,?,?,?,?,?,?,?)""",
        [
            ("Toyota", "Camry", 2022, "А123ВС77", "XW7BF4FK00S123456",
             "Комфорт", "АКПП", 5, 4500, "Свободен"),
            ("Kia", "Rio", 2021, "В456ЕК77", "Z94C241BBLR123456",
             "Эконом", "АКПП", 5, 2500, "Свободен"),
            ("BMW", "X5", 2023, "С789МН77", "WBAKS410X00R12345",
             "Бизнес", "АКПП", 5, 9000, "Арендован"),
            ("Lada", "Vesta", 2020, "Е012ОР77", "XTAGFL110LY123456",
             "Эконом", "МКПП", 5, 1800, "На обслуживании"),
            ("Hyundai", "Tucson", 2022, "К345СТ77", "TMAJ3815AMJ123456",
             "SUV", "АКПП", 5, 5500, "Свободен"),
        ]
    )

    cur.executemany(
        """INSERT INTO rentals(client_id, car_id, booking_date,
                               start_date, end_date, days, status, total_price)
           VALUES(?,?,?,?,?,?,?,?)""",
        [
            (1, 3, "2025-12-01", "2025-12-10", "2025-12-15",
             5, "Оплачена", 45000),
            (2, 2, "2025-12-05", "2025-12-20", "2025-12-23",
             3, "Подтверждена", 7500),
        ]
    )


if __name__ == "__main__":
    init_db()