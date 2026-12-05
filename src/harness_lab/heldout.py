"""Held-out test templates (protocol decision P1).

These templates are NEVER run (no episodes, no probes) before the Study 01
protocol is frozen. They are deliberately kept out of
`environment.TEMPLATES`, so `make_task` cannot reach them by accident.
Design rule: studies/01_geometry/heldout_templates.md.
"""
from __future__ import annotations

import random

from .environment import FIRST_NAMES, MAX_TRIES, Task

TEST_SEEDS = range(9001, 10000)

DEPARTMENTS = ["Sales", "Engineering", "Finance", "Marketing", "Support", "Legal"]
GENRES = ["Fantasy", "History", "Poetry", "Science", "Travel", "Crime"]
CATEGORIES = ["Books", "Games", "Garden", "Kitchen", "Toys", "Sports"]
COURSES = ["Algebra", "Biology", "Chemistry", "Drama", "Economics", "French", "Geography"]
PRODUCTS = ["Anvil", "Bucket", "Candle", "Drill", "Easel", "Funnel", "Globe", "Hammer",
            "Inkpot", "Jigsaw", "Kettle", "Ladder", "Mallet", "Needle"]
TITLES = ["Atlas", "Beacon", "Cinder", "Dune", "Ember", "Fable", "Garnet", "Harbor",
          "Iris", "Juniper", "Kestrel", "Lantern", "Meadow", "Nimbus", "Orchid", "Pebble"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def _retry(seed: int, build):
    rng = random.Random(seed)
    for _ in range(MAX_TRIES):
        result = build(rng)
        if result is not None:
            return result
    raise RuntimeError("generator failed")


def _task(name, seed, question, tables, sql, ordered=False):
    return Task(task_id=f"{name}-{seed}", template=name, seed=seed, question=question,
                tables=tables, reference_sql=sql, ordered=ordered)


CUSTOMERS = [("id", "INTEGER"), ("name", "TEXT")]
PEOPLE = CUSTOMERS


# H1 -----------------------------------------------------------------------------
def large_orders(seed: int) -> Task:
    """Filter. Some order has amount exactly X, so `>=` differs from `>`."""
    def build(rng):
        customers = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(3, 5)))]
        orders = [(oid, rng.randint(1, len(customers)), rng.randint(2, 60) * 5)
                  for oid in range(1, rng.randint(10, 16) + 1)]
        amounts = sorted({a for _, _, a in orders})
        if len(amounts) < 4:
            return None
        x = rng.choice(amounts[1:-2])  # some order has exactly x; some have more
        return customers, orders, x
    customers, orders, x = _retry(seed, build)
    return _task("large_orders", seed,
                 f"List all orders with an amount greater than {x}. Return the order id and the amount.",
                 {"customers": (CUSTOMERS, customers),
                  "orders": ([("id", "INTEGER"), ("customer_id", "INTEGER"), ("amount", "INTEGER")], orders)},
                 f"SELECT id, amount FROM orders WHERE amount > {x}")


# H2 -----------------------------------------------------------------------------
def books_per_genre(seed: int) -> Task:
    """Count per group via a lookup table. Every genre has at least one book."""
    def build(rng):
        genres = [(i + 1, g) for i, g in enumerate(rng.sample(GENRES, rng.randint(3, 5)))]
        titles = rng.sample(TITLES, rng.randint(8, 14))
        books = [(i + 1, t, rng.randint(1, len(genres))) for i, t in enumerate(titles)]
        if {b[2] for b in books} != {g[0] for g in genres}:
            return None
        return genres, books
    genres, books = _retry(seed, build)
    return _task("books_per_genre", seed,
                 "How many books are there in each genre? Return the genre name and the number of books.",
                 {"genres": ([("id", "INTEGER"), ("name", "TEXT")], genres),
                  "books": ([("id", "INTEGER"), ("title", "TEXT"), ("genre_id", "INTEGER")], books)},
                 "SELECT genres.name, COUNT(*) FROM books JOIN genres ON books.genre_id = genres.id "
                 "GROUP BY genres.id")


# H3 -----------------------------------------------------------------------------
def average_salary_by_department(seed: int) -> Task:
    """Average per group with rounding. At least one average is not a whole number."""
    def build(rng):
        depts = [(i + 1, d) for i, d in enumerate(rng.sample(DEPARTMENTS, rng.randint(3, 4)))]
        names = rng.sample(FIRST_NAMES, rng.randint(8, 12))
        emps = [(i + 1, n, rng.randint(1, len(depts)), rng.randint(250, 700) * 100 + rng.choice([0, 50]))
                for i, n in enumerate(names)]
        if {e[2] for e in emps} != {d[0] for d in depts}:
            return None
        sums = {}
        for _, _, d, s in emps:
            sums.setdefault(d, []).append(s)
        if all((sum(v) / len(v)) == round(sum(v) / len(v)) for v in sums.values()):
            return None
        return depts, emps
    depts, emps = _retry(seed, build)
    return _task("average_salary_by_department", seed,
                 "What is the average salary in each department? Return the department name and the "
                 "average salary rounded to 2 decimal places.",
                 {"departments": ([("id", "INTEGER"), ("name", "TEXT")], depts),
                  "employees": ([("id", "INTEGER"), ("name", "TEXT"), ("department_id", "INTEGER"),
                                 ("salary", "INTEGER")], emps)},
                 "SELECT departments.name, ROUND(AVG(employees.salary), 2) FROM employees "
                 "JOIN departments ON employees.department_id = departments.id GROUP BY departments.id")


# H4 -----------------------------------------------------------------------------
def amount_in_month(seed: int) -> Task:
    """Date filter returning a single value. Dates are ISO text; the target month
    occurs in two years, so filtering on the month alone is wrong."""
    def build(rng):
        year, month = rng.choice([2023, 2024]), rng.randint(1, 12)
        other_year = 2024 if year == 2023 else 2023
        orders = []
        for oid in range(1, rng.randint(14, 22) + 1):
            y = rng.choice([year, other_year])
            m = month if rng.random() < 0.4 else rng.randint(1, 12)
            orders.append((oid, rng.randint(1, 5), rng.randint(2, 60) * 5, f"{y}-{m:02d}-{rng.randint(1, 28):02d}"))
        hits = [o for o in orders if o[3].startswith(f"{year}-{month:02d}")]
        decoys = [o for o in orders if o[3][5:7] == f"{month:02d}" and not o[3].startswith(str(year))]
        if not hits or not decoys:
            return None
        return year, month, orders
    year, month, orders = _retry(seed, build)
    return _task("amount_in_month", seed,
                 f"What was the total amount of all orders placed in {MONTHS[month - 1]} {year}? "
                 "Return a single number.",
                 {"orders": ([("id", "INTEGER"), ("customer_id", "INTEGER"), ("amount", "INTEGER"),
                              ("order_date", "TEXT")], orders)},
                 f"SELECT SUM(amount) FROM orders WHERE order_date LIKE '{year}-{month:02d}-%'")


# H5 -----------------------------------------------------------------------------
def distinct_products_per_customer(seed: int) -> Task:
    """Distinct count through a bridge table. Some customer bought a product twice."""
    def build(rng):
        customers = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(3, 5)))]
        products = [(i + 1, p) for i, p in enumerate(rng.sample(PRODUCTS, rng.randint(4, 6)))]
        orders = [(oid, rng.randint(1, len(customers))) for oid in range(1, rng.randint(6, 10) + 1)]
        lines = [(oid, rng.randint(1, len(products)), rng.randint(1, 4))
                 for oid, _ in orders for _ in range(rng.randint(1, 3))]
        if {o[1] for o in orders} != {c[0] for c in customers}:
            return None
        bought = {}
        for oid, pid, _ in lines:
            bought.setdefault(dict(orders)[oid], []).append(pid)
        if not any(len(v) != len(set(v)) for v in bought.values()):
            return None
        return customers, products, orders, lines
    customers, products, orders, lines = _retry(seed, build)
    return _task("distinct_products_per_customer", seed,
                 "For each customer, how many different products have they bought? "
                 "Return the customer id and the number of different products.",
                 {"customers": (CUSTOMERS, customers),
                  "products": ([("id", "INTEGER"), ("name", "TEXT")], products),
                  "orders": ([("id", "INTEGER"), ("customer_id", "INTEGER")], orders),
                  "order_lines": ([("order_id", "INTEGER"), ("product_id", "INTEGER"),
                                   ("quantity", "INTEGER")], lines)},
                 "SELECT orders.customer_id, COUNT(DISTINCT order_lines.product_id) FROM orders "
                 "JOIN order_lines ON orders.id = order_lines.order_id GROUP BY orders.customer_id")


# H6 -----------------------------------------------------------------------------
def most_expensive_per_category(seed: int) -> Task:
    """Arg-max per group. The maximum price in each category is unique."""
    def build(rng):
        cats = rng.sample(CATEGORIES, rng.randint(3, 4))
        names = rng.sample(PRODUCTS, rng.randint(8, 12))
        products = [(i + 1, n, rng.choice(cats), rng.randint(2, 80) * 5) for i, n in enumerate(names)]
        for c in cats:
            prices = [p[3] for p in products if p[2] == c]
            if len(prices) < 2 or prices.count(max(prices)) != 1:
                return None
        return products
    products = _retry(seed, build)
    return _task("most_expensive_per_category", seed,
                 "For each category, which product is the most expensive? "
                 "Return the category and the product name.",
                 {"products": ([("id", "INTEGER"), ("name", "TEXT"), ("category", "TEXT"),
                                ("price", "INTEGER")], products)},
                 "SELECT p.category, p.name FROM products p WHERE p.price = "
                 "(SELECT MAX(price) FROM products q WHERE q.category = p.category)")


# H7 -----------------------------------------------------------------------------
def readers_without_loans(seed: int) -> Task:
    """Anti-join. At least one member has no loans and at least two have loans."""
    def build(rng):
        members = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(5, 8)))]
        titles = rng.sample(TITLES, rng.randint(5, 8))
        books = [(i + 1, t) for i, t in enumerate(titles)]
        active = rng.sample([m[0] for m in members], len(members) - rng.randint(1, 2))
        loans = [(lid, rng.choice(active), rng.randint(1, len(books))) for lid in range(1, rng.randint(6, 12) + 1)]
        if len({l[1] for l in loans}) < 2 or len({l[1] for l in loans}) == len(members):
            return None
        return members, books, loans
    members, books, loans = _retry(seed, build)
    return _task("readers_without_loans", seed,
                 "Which library members have never borrowed a book? Return their id and name.",
                 {"members": (PEOPLE, members),
                  "books": ([("id", "INTEGER"), ("title", "TEXT")], books),
                  "loans": ([("id", "INTEGER"), ("member_id", "INTEGER"), ("book_id", "INTEGER")], loans)},
                 "SELECT id, name FROM members WHERE id NOT IN (SELECT member_id FROM loans)")


# H8 -----------------------------------------------------------------------------
def employees_in_department(seed: int) -> Task:
    """Lookup by name. Department ids are shuffled per seed."""
    def build(rng):
        names = rng.sample(DEPARTMENTS, rng.randint(3, 5))
        ids = rng.sample(range(1, len(names) + 1), len(names))
        depts = sorted(zip(ids, names))
        emps = [(i + 1, n, rng.choice(ids)) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(7, 11)))]
        target = rng.choice(names)
        tid = dict((n, i) for i, n in depts)[target]
        if not any(e[2] == tid for e in emps) or all(e[2] == tid for e in emps):
            return None
        return depts, emps, target
    depts, emps, target = _retry(seed, build)
    return _task("employees_in_department", seed,
                 f"List the names of all employees who work in the {target} department.",
                 {"departments": ([("id", "INTEGER"), ("name", "TEXT")], depts),
                  "employees": ([("id", "INTEGER"), ("name", "TEXT"), ("department_id", "INTEGER")], emps)},
                 "SELECT employees.name FROM employees JOIN departments "
                 f"ON employees.department_id = departments.id WHERE departments.name = '{target}'")


# H9 -----------------------------------------------------------------------------
def students_per_course(seed: int) -> Task:
    """Many-to-many. Every course has a student; no duplicate enrollments."""
    def build(rng):
        students = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(6, 10)))]
        courses = [(i + 1, c) for i, c in enumerate(rng.sample(COURSES, rng.randint(3, 5)))]
        enrollments = sorted({(s[0], rng.randint(1, len(courses))) for s in students for _ in range(rng.randint(1, 3))})
        if {e[1] for e in enrollments} != {c[0] for c in courses}:
            return None
        return students, courses, enrollments
    students, courses, enrollments = _retry(seed, build)
    return _task("students_per_course", seed,
                 "How many students are enrolled in each course? Return the course title and the number of students.",
                 {"students": (PEOPLE, students),
                  "courses": ([("id", "INTEGER"), ("title", "TEXT")], courses),
                  "enrollments": ([("student_id", "INTEGER"), ("course_id", "INTEGER")], enrollments)},
                 "SELECT courses.title, COUNT(*) FROM enrollments JOIN courses "
                 "ON enrollments.course_id = courses.id GROUP BY courses.id")


# H10 ----------------------------------------------------------------------------
def direct_reports(seed: int) -> Task:
    """Self-join. Two to three managers; the top manager has no manager (NULL)."""
    def build(rng):
        names = rng.sample(FIRST_NAMES, rng.randint(7, 11))
        emps = [(1, names[0], None)]
        managers = [1]
        for i, n in enumerate(names[1:], start=2):
            emps.append((i, n, rng.choice(managers)))
            if len(managers) < 3 and rng.random() < 0.4:
                managers.append(i)
        counts = {}
        for _, _, m in emps:
            if m is not None:
                counts[m] = counts.get(m, 0) + 1
        if len(counts) < 2:
            return None
        return emps
    emps = _retry(seed, build)
    return _task("direct_reports", seed,
                 "For each manager, how many employees report directly to them? Return the manager's name "
                 "and the number of direct reports. Only include employees who have at least one direct report.",
                 {"employees": ([("id", "INTEGER"), ("name", "TEXT"), ("manager_id", "INTEGER")], emps)},
                 "SELECT m.name, COUNT(*) FROM employees e JOIN employees m ON e.manager_id = m.id "
                 "GROUP BY m.id")


# H11 ----------------------------------------------------------------------------
def sales_share_by_category(seed: int) -> Task:
    """Percentage of total. Integer division (100 * part / total) gives a different answer."""
    def build(rng):
        cats = rng.sample(CATEGORIES, rng.randint(3, 4))
        products = [(i + 1, n, rng.choice(cats)) for i, n in enumerate(rng.sample(PRODUCTS, rng.randint(6, 9)))]
        sales = [(sid, rng.randint(1, len(products)), rng.randint(1, 50) * 3) for sid in range(1, rng.randint(10, 16) + 1)]
        cat_of = {p[0]: p[2] for p in products}
        totals = {}
        for _, pid, a in sales:
            totals[cat_of[pid]] = totals.get(cat_of[pid], 0) + a
        total = sum(totals.values())
        if len(totals) < 3 or all((100 * v) % total == 0 for v in totals.values()):
            return None
        # Avoid exact half-way cases at 1 decimal (SQLite and Python round them differently).
        if any((2000 * v) % total == 0 and ((2000 * v) // total) % 2 == 1 for v in totals.values()):
            return None
        return products, sales
    products, sales = _retry(seed, build)
    return _task("sales_share_by_category", seed,
                 "What percentage of the total sales amount comes from each product category? "
                 "Return the category and the percentage rounded to 1 decimal place. "
                 "Only include categories that have sales.",
                 {"products": ([("id", "INTEGER"), ("name", "TEXT"), ("category", "TEXT")], products),
                  "sales": ([("id", "INTEGER"), ("product_id", "INTEGER"), ("amount", "INTEGER")], sales)},
                 "SELECT products.category, ROUND(100.0 * SUM(sales.amount) / (SELECT SUM(amount) FROM sales), 1) "
                 "FROM sales JOIN products ON sales.product_id = products.id GROUP BY products.category")


# H12 ----------------------------------------------------------------------------
def top_selling_products(seed: int) -> Task:
    """Top-N with join, ordered. The three highest totals are distinct."""
    def build(rng):
        products = [(i + 1, n) for i, n in enumerate(rng.sample(PRODUCTS, rng.randint(4, 7)))]
        sales = [(sid, rng.randint(1, len(products)), rng.randint(1, 9)) for sid in range(1, rng.randint(10, 16) + 1)]
        units = {}
        for _, pid, q in sales:
            units[pid] = units.get(pid, 0) + q
        top = sorted(units.values(), reverse=True)[:3]
        if len(top) < 3 or len(set(top)) != 3:
            return None
        ranked = sorted(units, key=lambda p: -units[p])[:2]
        if ranked == sorted(ranked):  # top 2 must not already be in id order
            return None
        return products, sales
    products, sales = _retry(seed, build)
    return _task("top_selling_products", seed,
                 "Which 2 products have sold the most units in total? List them from most to least units, "
                 "returning the product name and the total units sold.",
                 {"products": ([("id", "INTEGER"), ("name", "TEXT")], products),
                  "sales": ([("id", "INTEGER"), ("product_id", "INTEGER"), ("quantity", "INTEGER")], sales)},
                 "SELECT products.name, SUM(sales.quantity) AS units FROM sales JOIN products "
                 "ON sales.product_id = products.id GROUP BY products.id ORDER BY units DESC LIMIT 2",
                 ordered=True)


HELDOUT_TEMPLATES = {f.__name__: f for f in [
    large_orders, books_per_genre, average_salary_by_department, amount_in_month,
    distinct_products_per_customer, most_expensive_per_category, readers_without_loans,
    employees_in_department, students_per_course, direct_reports, sales_share_by_category,
    top_selling_products,
]}
