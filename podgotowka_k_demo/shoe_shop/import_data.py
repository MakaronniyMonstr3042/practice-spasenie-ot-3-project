import sqlite3
import zipfile
import xml.etree.ElementTree as ET
import re
import posixpath
import unicodedata
import os
from datetime import datetime, timedelta

DB_PATH = "shop.db"
NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def col_to_idx(col):
    index = 0
    for char in col:
        index = index * 26 + ord(char) - ord("A") + 1
    return index - 1


def read_xlsx(path):
    with zipfile.ZipFile(path) as archive:
        shared = []

        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))

            for item in root.findall("a:si", NS):
                shared.append("".join(
                    text.text or ""
                    for text in item.iter(f"{{{MAIN_NS}}}t")
                ))

        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        sheets = workbook.findall(".//a:sheet", NS)

        if not sheets:
            return []

        rid = sheets[0].get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )

        relationships = ET.fromstring(
            archive.read("xl/_rels/workbook.xml.rels")
        )

        rel_map = {
            item.get("Id"): item.get("Target")
            for item in relationships.findall(f"{{{REL_NS}}}Relationship")
        }

        target = rel_map.get(rid)

        if not target:
            raise ValueError(f"Лист не найден в файле {path}")

        if target.startswith("/"):
            target = target.lstrip("/")
        else:
            target = posixpath.normpath(posixpath.join("xl", target))

        root = ET.fromstring(archive.read(target))
        sheet_data = root.find(".//a:sheetData", NS)

        if sheet_data is None:
            return []

        result = []

        for row in sheet_data.findall("a:row", NS):
            cells = {}

            for cell in row.findall("a:c", NS):
                match = re.match(r"[A-Z]+", cell.get("r", ""))

                if not match:
                    continue

                index = col_to_idx(match.group())
                cell_type = cell.get("t")
                value = cell.find("a:v", NS)

                if cell_type == "inlineStr":
                    value = "".join(
                        item.text or ""
                        for item in cell.iter(f"{{{MAIN_NS}}}t")
                    )
                elif value is None:
                    value = ""
                elif cell_type == "s":
                    value = shared[int(value.text)]
                else:
                    value = value.text or ""

                cells[index] = str(value)

            if cells:
                result.append([
                    cells.get(i, "") for i in range(max(cells) + 1)
                ])

        return result


def get(row, index):
    return str(row[index]).strip() if index < len(row) else ""


def number(value, default=0):
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def parse_date(value):
    if not value:
        return ""

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass

    try:
        return (
            datetime(1899, 12, 30) + timedelta(days=float(value))
        ).strftime("%Y-%m-%d")
    except ValueError:
        return value


def normalize_name(value):
    value = unicodedata.normalize("NFKC", str(value))
    return " ".join(value.replace("\xa0", " ").split()).casefold()


def get_or_create(cur, table, name):
    cur.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    result = cur.fetchone()

    if result:
        return result[0]

    cur.execute(f"INSERT INTO {table}(name) VALUES (?)", (name,))
    return cur.lastrowid


def find_product_id(cur, name, manufacturer):
    wanted_name = normalize_name(name)
    wanted_manufacturer = normalize_name(manufacturer)

    cur.execute("""
        SELECT p.id, p.name, m.name
        FROM Products p
        JOIN Manufacturers m ON m.id = p.manufacturer_id
    """)

    products = cur.fetchall()

    for product_id, product_name, manufacturer_name in products:
        if (
            normalize_name(product_name) == wanted_name
            and normalize_name(manufacturer_name) == wanted_manufacturer
        ):
            return product_id

    matches = []

    for product_id, product_name, manufacturer_name in products:
        if normalize_name(manufacturer_name) != wanted_manufacturer:
            continue

        normalized_product = normalize_name(product_name)
        short_name = re.split(
            r"\s+[—–-]\s+", normalized_product, maxsplit=1
        )[0]

        if wanted_name == short_name:
            matches.append(product_id)

    return matches[0] if len(matches) == 1 else None


def log(message):
    print(f"[ИМПОРТ] {message}")


def import_sizes(cur):
    rows = read_xlsx("Sizes_import.xlsx")
    count = 0

    for row in rows[1:]:
        value = get(row, 0)

        if value:
            cur.execute(
                "INSERT OR IGNORE INTO Sizes(value) VALUES (?)",
                (value,)
            )
            count += 1

    log(f"Размеров обработано: {count}")


def import_users(cur):
    rows = read_xlsx("Users_import.xlsx")
    count = 0

    for row in rows[1:]:
        if len(row) < 5 or not get(row, 3):
            continue

        cur.execute("""
            INSERT OR IGNORE INTO Users
            (last_name, first_name, middle_name, login, role)
            VALUES (?, ?, ?, ?, ?)
        """, tuple(get(row, i) for i in range(5)))

        count += 1

    log(f"Пользователей обработано: {count}")


def import_products(cur):
    rows = read_xlsx("Products_import.xlsx")
    count = 0

    for row in rows[1:]:
        if len(row) < 8 or not get(row, 3):
            continue

        category_id = get_or_create(cur, "Categories", get(row, 0))
        manufacturer_id = get_or_create(
            cur, "Manufacturers", get(row, 4)
        )

        name = get(row, 3)
        price = number(get(row, 7))

        cur.execute("""
            INSERT OR IGNORE INTO Products
            (category_id, manufacturer_id, name, subcategory,
             description, composition, price, image)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            category_id,
            manufacturer_id,
            name,
            get(row, 1),
            get(row, 5),
            get(row, 6),
            price,
            get(row, 2)
        ))

        cur.execute("""
            UPDATE Products
            SET image = ?, price = ?, description = ?, composition = ?
            WHERE name = ? AND manufacturer_id = ?
        """, (
            get(row, 2),
            price,
            get(row, 5),
            get(row, 6),
            name,
            manufacturer_id
        ))

        count += 1

    log(f"Товаров обработано: {count}")


def import_stock(cur):
    rows = read_xlsx("Stock_Items_import.xlsx")
    count = 0
    missing = 0

    for row in rows[1:]:
        if len(row) < 4 or not get(row, 0):
            continue

        name = get(row, 0)
        manufacturer = get(row, 1)
        size = get(row, 2)
        quantity = int(number(get(row, 3)))

        product_id = find_product_id(cur, name, manufacturer)

        if product_id is None:
            log(f"Товар не найден: {name} / {manufacturer}")
            missing += 1
            continue

        cur.execute(
            "INSERT OR IGNORE INTO Sizes(value) VALUES (?)",
            (size,)
        )

        cur.execute("SELECT id FROM Sizes WHERE value = ?", (size,))
        size_id = cur.fetchone()[0]

        cur.execute("""
            INSERT INTO Stock(product_id, size_id, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(product_id, size_id)
            DO UPDATE SET quantity = excluded.quantity
        """, (product_id, size_id, quantity))

        count += 1

    log(f"Строк склада обработано: {count}")
    log(f"Не найдено товаров для склада: {missing}")


def import_orders(cur):
    rows = read_xlsx("Orders_import.xlsx")
    order_cache = {}
    count_orders = 0
    count_items = 0
    missing = 0

    for row in rows[1:]:
        if len(row) < 9 or not get(row, 0):
            continue

        order_num = get(row, 0)
        order_date = parse_date(get(row, 1))
        fio = get(row, 2).split()

        name = get(row, 4)
        manufacturer = get(row, 5)
        size = get(row, 6)
        quantity = int(number(get(row, 7), 1))
        price = number(get(row, 8))

        if quantity <= 0:
            quantity = 1

        product_id = find_product_id(cur, name, manufacturer)

        if product_id is None:
            log(f"Позиция товара не найдена: {name} / {manufacturer}")
            missing += 1
            continue

        cur.execute("""
            SELECT s.id
            FROM Stock s
            JOIN Sizes sz ON sz.id = s.size_id
            WHERE s.product_id = ? AND sz.value = ?
        """, (product_id, size))

        stock = cur.fetchone()

        if not stock:
            log(f"Позиция склада не найдена: {name} / {size}")
            missing += 1
            continue

        last_name = fio[0] if len(fio) > 0 else ""
        first_name = fio[1] if len(fio) > 1 else ""
        middle_name = fio[2] if len(fio) > 2 else ""

        cur.execute("""
            SELECT id FROM Users
            WHERE last_name = ? AND first_name = ?
        """, (last_name, first_name))

        user = cur.fetchone()

        if user:
            user_id = user[0]
        else:
            login = "guest_" + order_num

            cur.execute("""
                INSERT INTO Users
                (last_name, first_name, middle_name, login, role)
                VALUES (?, ?, ?, ?, 'Авторизованный пользователь')
            """, (last_name, first_name, middle_name, login))

            user_id = cur.lastrowid

        if order_num not in order_cache:
            cur.execute("""
                INSERT INTO Orders(order_date, user_id)
                VALUES (?, ?)
            """, (order_date, user_id))

            order_cache[order_num] = cur.lastrowid
            count_orders += 1

        order_id = order_cache[order_num]

        cur.execute("""
            INSERT INTO OrderItems(order_id, stock_id, quantity, unit_price)
            VALUES (?, ?, ?, ?)
        """, (order_id, stock[0], quantity, price))

        count_items += 1

    log(f"Заказов: {count_orders}")
    log(f"Позиций заказов: {count_items}")
    log(f"Пропущенных позиций: {missing}")


def main():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            "Не найдена shop.db. Сначала запустите create_db.py"
        )

    required_files = (
        "Products_import.xlsx",
        "Stock_Items_import.xlsx",
        "Sizes_import.xlsx",
        "Orders_import.xlsx",
        "Users_import.xlsx"
    )

    for file in required_files:
        if not os.path.isfile(file):
            raise FileNotFoundError(f"Не найден файл: {file}")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    try:
        import_sizes(cur)
        import_users(cur)
        import_products(cur)
        import_stock(cur)
        import_orders(cur)

        conn.commit()

        log("Импорт завершён!")

        for table in (
            "Users", "Categories", "Manufacturers", "Products",
            "Sizes", "Stock", "Orders", "OrderItems"
        ):
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            print(f"{table}: {cur.fetchone()[0]}")

        print(
            "Ошибки внешних ключей:",
            conn.execute("PRAGMA foreign_key_check").fetchall()
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
