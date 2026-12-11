"""Replication templates (protocol P12): a second set of held-out templates.

Never run before the replication plan (iteration 06) is committed. Not in
`environment.TEMPLATES` or `heldout.HELDOUT_TEMPLATES`.
Design rule: studies/01_geometry/replication_templates.md.
"""
from __future__ import annotations

from datetime import date, timedelta
from fractions import Fraction

from .environment import FIRST_NAMES, Task
from .heldout import COURSES, DEPARTMENTS, PRODUCTS, _retry, _task

COUNTRIES = ["Norway", "Spain", "Japan", "Brazil", "Canada", "Kenya", "Poland", "Chile"]
CITIES = ["Oslo", "Lyon", "Porto", "Graz", "Turku", "Malmo", "Ghent", "Bergen"]
AUTHORS = ["Adler", "Borg", "Castro", "Dahl", "Ekberg", "Fodor", "Grant", "Holm"]
ROOM_TYPES = ["single", "double", "suite"]
STAFF = ["Quinn", "Rosa", "Sven", "Tara", "Uma", "Viktor", "Wendy", "Yusuf"]

GUESTS = [("id", "INTEGER"), ("name", "TEXT"), ("country", "TEXT")]
PEOPLE = [("id", "INTEGER"), ("name", "TEXT")]
EMPLOYEES_SAL = [("id", "INTEGER"), ("name", "TEXT"), ("department_id", "INTEGER"), ("salary", "INTEGER")]


def _guests(rng, lo, hi, countries):
    return [(i + 1, n, rng.choice(countries)) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(lo, hi)))]


# R1 -----------------------------------------------------------------------------
def guests_from_country(seed: int) -> Task:
    """Filter on text. At least one guest from C and at least one from elsewhere."""
    def build(rng):
        countries = rng.sample(COUNTRIES, rng.randint(3, 4))
        guests = _guests(rng, 6, 10, countries)
        target = rng.choice(countries)
        hits = [g for g in guests if g[2] == target]
        if not hits or len(hits) == len(guests):
            return None
        return guests, target
    guests, target = _retry(seed, build)
    return _task("guests_from_country", seed,
                 f"List the names of all hotel guests who come from {target}.",
                 {"guests": (GUESTS, guests)},
                 f"SELECT name FROM guests WHERE country = '{target}'")


# R2 -----------------------------------------------------------------------------
def highest_room_price(seed: int):
    """Single aggregate over one table."""
    def build(rng):
        rooms = [(i + 1, 100 + i + 1, rng.choice(ROOM_TYPES), rng.randint(12, 90) * 5)
                 for i in range(rng.randint(6, 12))]
        return rooms
    rooms = _retry(seed, build)
    return _task("highest_room_price", seed,
                 "What is the highest price per night of any room in the hotel? Return a single number.",
                 {"rooms": ([("id", "INTEGER"), ("room_number", "INTEGER"), ("room_type", "TEXT"),
                             ("price_per_night", "INTEGER")], rooms)},
                 "SELECT MAX(price_per_night) FROM rooms")


# R3 -----------------------------------------------------------------------------
def prolific_authors(seed: int):
    """HAVING via lookup. Some author has exactly 2 books (so >= 2 is wrong), some more than 2."""
    def build(rng):
        authors = [(i + 1, n) for i, n in enumerate(rng.sample(AUTHORS, rng.randint(4, 6)))]
        books = [(i + 1, f"Book {i + 1}", rng.randint(1, len(authors))) for i in range(rng.randint(10, 16))]
        cnt = {}
        for _, _, a in books:
            cnt[a] = cnt.get(a, 0) + 1
        if 2 not in cnt.values() or not any(v > 2 for v in cnt.values()):
            return None
        return authors, books
    authors, books = _retry(seed, build)
    return _task("prolific_authors", seed,
                 "Which authors have written more than 2 books? Return the author's name.",
                 {"authors": (PEOPLE, authors),
                  "books": ([("id", "INTEGER"), ("title", "TEXT"), ("author_id", "INTEGER")], books)},
                 "SELECT authors.name FROM authors JOIN books ON books.author_id = authors.id "
                 "GROUP BY authors.id HAVING COUNT(*) > 2")


# R4 -----------------------------------------------------------------------------
def loans_per_member(seed: int):
    """Outer join. At least one member has no loans."""
    def build(rng):
        members = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(5, 8)))]
        active = rng.sample([m[0] for m in members], len(members) - rng.randint(1, 2))
        loans = [(lid, rng.choice(active), rng.randint(1, 20)) for lid in range(1, rng.randint(6, 12) + 1)]
        if len({l[1] for l in loans}) == len(members):
            return None
        return members, loans
    members, loans = _retry(seed, build)
    return _task("loans_per_member", seed,
                 "How many loans does each library member have? Return the member's name and the number "
                 "of loans. Include members with no loans (with 0).",
                 {"members": (PEOPLE, members),
                  "loans": ([("id", "INTEGER"), ("member_id", "INTEGER"), ("book_id", "INTEGER")], loans)},
                 "SELECT members.name, COUNT(loans.id) FROM members LEFT JOIN loans "
                 "ON loans.member_id = members.id GROUP BY members.id")


# R5 -----------------------------------------------------------------------------
def salary_per_office_city(seed: int):
    """Join chain employees -> departments -> offices. Some city hosts two departments;
    every city has employees."""
    def build(rng):
        cities = rng.sample(CITIES, rng.randint(2, 3))
        offices = [(i + 1, c) for i, c in enumerate(cities)]
        depts = [(i + 1, d, rng.randint(1, len(offices))) for i, d in enumerate(rng.sample(DEPARTMENTS, rng.randint(3, 5)))]
        emps = [(i + 1, n, rng.randint(1, len(depts)), rng.randint(250, 700) * 100)
                for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(8, 12)))]
        office_of = {d[0]: d[2] for d in depts}
        per_office = {}
        for d in depts:
            per_office[d[2]] = per_office.get(d[2], 0) + 1
        if max(per_office.values()) < 2:
            return None
        if {office_of[e[2]] for e in emps} != {o[0] for o in offices}:
            return None
        return offices, depts, emps
    offices, depts, emps = _retry(seed, build)
    return _task("salary_per_office_city", seed,
                 "What is the total salary paid to employees in each office city? Return the city and the "
                 "total salary.",
                 {"offices": ([("id", "INTEGER"), ("city", "TEXT")], offices),
                  "departments": ([("id", "INTEGER"), ("name", "TEXT"), ("office_id", "INTEGER")], depts),
                  "employees": (EMPLOYEES_SAL, emps)},
                 "SELECT offices.city, SUM(employees.salary) FROM employees "
                 "JOIN departments ON employees.department_id = departments.id "
                 "JOIN offices ON departments.office_id = offices.id GROUP BY offices.id")


# R6 -----------------------------------------------------------------------------
def all_people_names(seed: int):
    """Union. At least one name is both a member and a staff name (UNION ALL is wrong)."""
    def build(rng):
        pool = FIRST_NAMES + STAFF
        members = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(4, 7)))]
        staff = [(i + 1, n) for i, n in enumerate(rng.sample(pool, rng.randint(3, 5)))]
        if not {m[1] for m in members} & {s[1] for s in staff}:
            return None
        if not {s[1] for s in staff} - {m[1] for m in members}:
            return None
        return members, staff
    members, staff = _retry(seed, build)
    return _task("all_people_names", seed,
                 "List every name that appears among the library's members or its staff. "
                 "Each name should appear only once.",
                 {"members": (PEOPLE, members), "staff": (PEOPLE, staff)},
                 "SELECT name FROM members UNION SELECT name FROM staff")


# R7 -----------------------------------------------------------------------------
def second_highest_salary(seed: int):
    """Distinct ranking. The highest salary is shared by two employees."""
    def build(rng):
        names = rng.sample(FIRST_NAMES, rng.randint(6, 10))
        sal = [rng.randint(250, 700) * 100 for _ in names]
        top = max(sal)
        i = rng.randrange(len(sal))
        if sal[i] == top:
            return None
        sal[i] = top
        if len(set(sal)) < 3:
            return None
        emps = [(k + 1, n, rng.randint(1, 3), s) for k, (n, s) in enumerate(zip(names, sal))]
        return emps
    emps = _retry(seed, build)
    return _task("second_highest_salary", seed,
                 "What is the second highest salary amount among the employees? If several employees share "
                 "the highest salary, that amount counts once. Return a single number.",
                 {"employees": (EMPLOYEES_SAL, emps)},
                 "SELECT MAX(salary) FROM employees WHERE salary < (SELECT MAX(salary) FROM employees)")


# R8 -----------------------------------------------------------------------------
def above_department_average(seed: int):
    """Correlated subquery. No salary equals its department average; the answer differs
    from 'above the overall average'."""
    def build(rng):
        depts = [(i + 1, d) for i, d in enumerate(rng.sample(DEPARTMENTS, rng.randint(2, 3)))]
        emps = [(i + 1, n, rng.randint(1, len(depts)), rng.randint(250, 700) * 100)
                for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(7, 11)))]
        by = {}
        for e in emps:
            by.setdefault(e[2], []).append(e[3])
        avg = {d: Fraction(sum(v), len(v)) for d, v in by.items()}
        if any(e[3] == avg[e[2]] for e in emps):
            return None
        overall = Fraction(sum(e[3] for e in emps), len(emps))
        local = {e[0] for e in emps if e[3] > avg[e[2]]}
        if not local or local == {e[0] for e in emps if e[3] > overall}:
            return None
        return depts, emps
    depts, emps = _retry(seed, build)
    return _task("above_department_average", seed,
                 "Which employees earn more than the average salary of their own department? "
                 "Return the employee's name.",
                 {"departments": ([("id", "INTEGER"), ("name", "TEXT")], depts),
                  "employees": (EMPLOYEES_SAL, emps)},
                 "SELECT e.name FROM employees e WHERE e.salary > "
                 "(SELECT AVG(salary) FROM employees f WHERE f.department_id = e.department_id)")


# R9 -----------------------------------------------------------------------------
def guest_countries(seed: int):
    """Distinct values. Some country occurs more than once."""
    def build(rng):
        guests = _guests(rng, 6, 10, rng.sample(COUNTRIES, rng.randint(3, 5)))
        if len({g[2] for g in guests}) == len(guests):
            return None
        return guests
    guests = _retry(seed, build)
    return _task("guest_countries", seed,
                 "Which countries do the hotel's guests come from? List each country once.",
                 {"guests": (GUESTS, guests)},
                 "SELECT DISTINCT country FROM guests")


# R10 ----------------------------------------------------------------------------
def nights_per_guest(seed: int):
    """Date arithmetic. ISO dates; some stay crosses a month boundary (so subtracting
    day numbers is wrong); some guest has two bookings; some guest has none."""
    def build(rng):
        guests = _guests(rng, 4, 6, COUNTRIES)
        bookings = []
        for bid in range(1, rng.randint(5, 9) + 1):
            start = date(2024, rng.randint(1, 12), rng.randint(1, 28))
            end = start + timedelta(days=rng.randint(1, 9))
            bookings.append((bid, rng.randint(1, len(guests)), start.isoformat(), end.isoformat()))
        booked = [b[1] for b in bookings]
        if len(set(booked)) == len(guests) or len(set(booked)) == len(booked):
            return None
        if not any(b[2][5:7] != b[3][5:7] for b in bookings):
            return None
        return guests, bookings
    guests, bookings = _retry(seed, build)
    return _task("nights_per_guest", seed,
                 "For each guest who has bookings, how many nights have they booked in total? A stay from "
                 "check-in to check-out date counts the days between them. Return the guest's name and the "
                 "total number of nights.",
                 {"guests": (GUESTS, guests),
                  "bookings": ([("id", "INTEGER"), ("guest_id", "INTEGER"), ("check_in", "TEXT"),
                                ("check_out", "TEXT")], bookings)},
                 "SELECT guests.name, SUM(julianday(bookings.check_out) - julianday(bookings.check_in)) "
                 "FROM bookings JOIN guests ON bookings.guest_id = guests.id GROUP BY guests.id")


# R11 ----------------------------------------------------------------------------
def average_order_total(seed: int):
    """Aggregate of aggregates. Some order has several lines, so the average line value
    differs; no exact half-way case at 2 decimals."""
    def build(rng):
        orders = [(oid, rng.randint(1, 5)) for oid in range(1, rng.randint(4, 8) + 1)]
        lines = [(oid, rng.choice(PRODUCTS), rng.randint(1, 4), rng.randint(2, 40))
                 for oid, _ in orders for _ in range(rng.randint(1, 3))]
        tot = {}
        for oid, _, q, p in lines:
            tot[oid] = tot.get(oid, 0) + q * p
        avg = Fraction(sum(tot.values()), len(tot))
        line_avg = Fraction(sum(q * p for _, _, q, p in lines), len(lines))
        if avg == line_avg:
            return None
        x = avg * 1000
        if x.denominator == 1 and x.numerator % 10 == 5:
            return None
        return orders, lines
    orders, lines = _retry(seed, build)
    return _task("average_order_total", seed,
                 "What is the average order total, where an order's total is the sum of quantity times "
                 "unit price over its lines? Return a single number rounded to 2 decimal places.",
                 {"orders": ([("id", "INTEGER"), ("customer_id", "INTEGER")], orders),
                  "order_lines": ([("order_id", "INTEGER"), ("product", "TEXT"), ("quantity", "INTEGER"),
                                   ("unit_price", "INTEGER")], lines)},
                 "SELECT ROUND(AVG(total), 2) FROM (SELECT order_id, SUM(quantity * unit_price) AS total "
                 "FROM order_lines GROUP BY order_id)")


# R12 ----------------------------------------------------------------------------
def top_student_in_course(seed: int):
    """Top-1 with filter and two joins. The best grade in course C is unique, and the best
    student in C is not the best student overall."""
    def build(rng):
        students = [(i + 1, n) for i, n in enumerate(rng.sample(FIRST_NAMES, rng.randint(5, 8)))]
        courses = [(i + 1, c) for i, c in enumerate(rng.sample(COURSES, rng.randint(3, 4)))]
        grades = sorted({(s[0], rng.randint(1, len(courses))) for s in students for _ in range(2)})
        grades = [(s, c, rng.randint(40, 100)) for s, c in grades]
        target = rng.randint(1, len(courses))
        in_c = [g for g in grades if g[1] == target]
        if len(in_c) < 2:
            return None
        best = max(g[2] for g in in_c)
        if [g[2] for g in in_c].count(best) != 1:
            return None
        overall = max(grades, key=lambda g: g[2])
        if [g[2] for g in grades].count(overall[2]) != 1 or overall[1] == target:
            return None
        return students, courses, grades, dict(courses)[target]
    students, courses, grades, title = _retry(seed, build)
    return _task("top_student_in_course", seed,
                 f"Which student has the highest grade in the {title} course? Return the student's name "
                 "and the grade.",
                 {"students": (PEOPLE, students),
                  "courses": ([("id", "INTEGER"), ("title", "TEXT")], courses),
                  "grades": ([("student_id", "INTEGER"), ("course_id", "INTEGER"), ("grade", "INTEGER")], grades)},
                 "SELECT students.name, grades.grade FROM grades JOIN students ON grades.student_id = students.id "
                 f"JOIN courses ON grades.course_id = courses.id WHERE courses.title = '{title}' "
                 "ORDER BY grades.grade DESC LIMIT 1")


REPLICATION_TEMPLATES = {f.__name__: f for f in [
    guests_from_country, highest_room_price, prolific_authors, loans_per_member,
    salary_per_office_city, all_people_names, second_highest_salary, above_department_average,
    guest_countries, nights_per_guest, average_order_total, top_student_in_course,
]}
