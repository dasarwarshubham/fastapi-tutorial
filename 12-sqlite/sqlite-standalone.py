import sqlite3

# 1. Connect, enable Row dict-like access, and enforce foreign keys
conn = sqlite3.connect(":memory:")  # Replace with "example.db" for persistence
conn.row_factory = sqlite3.Row
cursor = conn.cursor()
cursor.execute("PRAGMA foreign_keys = ON;")


def run_query(title: str, sql: str, params: tuple = ()):
    print(f"\n=== {title} ===")
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    if not rows:
        print("  (no rows)")
    for row in rows:
        print(" ", dict(row))


# 2. Schema: Users (with self-referencing manager_id), Orders, Products, Order Items
cursor.executescript("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    role TEXT DEFAULT 'member',
    city TEXT,
    age INTEGER,
    manager_id INTEGER REFERENCES users(id)
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    status TEXT NOT NULL,
    total REAL NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL
);

CREATE TABLE order_items (
    order_id INTEGER REFERENCES orders(id),
    product_id INTEGER REFERENCES products(id),
    quantity INTEGER NOT NULL,
    PRIMARY KEY (order_id, product_id)
);
""")

# 3. Seed Sample Data
with conn:
    cursor.executemany(
        "INSERT INTO users (id, name, email, role, city, age, manager_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            (1, "Alice", "alice@example.com", "admin", "Pune", 32, None),
            (2, "Bob", "bob@example.com", "member", "Mumbai", 27, 1),
            (3, "Charlie", None, "member", "Pune", 24, 1),
            (4, "Diana", "diana@work.org", "editor", "Nagpur", 35, 2),
            (
                5,
                "Evan",
                "evan_99@example.com",
                "member",
                "Delhi",
                29,
                None,
            ),  # No orders
        ],
    )
    cursor.executemany(
        "INSERT INTO orders (id, user_id, status, total, created_at) VALUES (?, ?, ?, ?, ?)",
        [
            (101, 1, "paid", 2500.0, "2026-11-01"),
            (102, 1, "shipped", 1200.0, "2026-11-15"),
            (103, 2, "paid", 800.0, "2026-11-20"),
            (104, 3, "cancelled", 450.0, "2026-12-01"),
            (105, None, "paid", 300.0, "2026-12-05"),  # Guest order (no user_id)
        ],
    )
    cursor.executemany(
        "INSERT INTO products (id, name, category, price) VALUES (?, ?, ?, ?)",
        [
            (1, "Mechanical Keyboard", "Electronics", 1200.0),
            (2, "USB-C Hub", "Electronics", 800.0),
            (3, "Desk Mat", "Accessories", 450.0),
            (4, "Laptop Stand", "Accessories", 850.0),
        ],
    )
    cursor.executemany(
        "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
        [
            (101, 1, 1),
            (101, 2, 1),
            (102, 1, 1),
            (103, 2, 1),
            (104, 3, 1),
        ],
    )

# ==============================================================================
# PART A: ALL JOINS
# ==============================================================================

# 1. INNER JOIN: Only matching rows in both tables
run_query(
    "INNER JOIN (Users with Orders)",
    """
    SELECT u.name, o.id AS order_id, o.status, o.total
    FROM users u
    INNER JOIN orders o ON u.id = o.user_id
    """,
)

# 2. LEFT JOIN: All users, even those with zero orders (NULL on right)
run_query(
    "LEFT JOIN (All Users + Optional Orders)",
    """
    SELECT u.name, o.id AS order_id, o.total
    FROM users u
    LEFT JOIN orders o ON u.id = o.user_id
    """,
)

# 3. LEFT ANTI-JOIN: Find users who have NEVER placed an order
run_query(
    "LEFT JOIN + IS NULL (Users with NO Orders)",
    """
    SELECT u.id, u.name
    FROM users u
    LEFT JOIN orders o ON u.id = o.user_id
    WHERE o.id IS NULL
    """,
)

# 4. RIGHT JOIN (Supported in SQLite 3.39.0+ / Python 3.11+): All orders, including guest orders
run_query(
    "RIGHT JOIN (All Orders including Guest Orders)",
    """
    SELECT u.name, o.id AS order_id, o.total
    FROM users u
    RIGHT JOIN orders o ON u.id = o.user_id
    """,
)

# 5. FULL OUTER JOIN (SQLite 3.39.0+): All users AND all orders, matched where possible
run_query(
    "FULL OUTER JOIN (All Users + All Orders)",
    """
    SELECT u.name, o.id AS order_id, o.total
    FROM users u
    FULL OUTER JOIN orders o ON u.id = o.user_id
    """,
)

# 6. SELF JOIN: Join a table to itself (Employee -> Manager)
run_query(
    "SELF JOIN (User -> Manager)",
    """
    SELECT emp.name AS employee, mgr.name AS manager
    FROM users emp
    LEFT JOIN users mgr ON emp.manager_id = mgr.id
    """,
)

# 7. CROSS JOIN: Cartesian product (every user paired with every category)
run_query(
    "CROSS JOIN (Users x Distinct Categories)",
    """
    SELECT u.name, c.category
    FROM users u
    CROSS JOIN (SELECT DISTINCT category FROM products) c
    LIMIT 6
    """,
)

# 8. MULTI-TABLE JOIN (4 tables: users -> orders -> order_items -> products)
run_query(
    "MULTI-TABLE JOIN (User Order Line Items)",
    """
    SELECT u.name, o.id AS order_id, p.name AS product, oi.quantity, (p.price * oi.quantity) AS line_total
    FROM users u
    JOIN orders o ON u.id = o.user_id
    JOIN order_items oi ON o.id = oi.order_id
    JOIN products p ON oi.product_id = p.id
    """,
)

# ==============================================================================
# PART B: ALL FILTERS (WHERE CLAUSES)
# ==============================================================================

# 9. Comparison & Logical Operators (=, !=, >, >=, AND, OR, NOT)
run_query(
    "FILTER: Comparison + Logical (AND / OR / NOT)",
    """
    SELECT name, city, age, role
    FROM users
    WHERE (city = ? OR city = ?)
      AND age >= ?
      AND NOT role = ?
    """,
    ("Pune", "Mumbai", 25, "guest"),
)

# 10. BETWEEN (Inclusive range) & IN (Membership list)
run_query(
    "FILTER: BETWEEN and IN",
    """
    SELECT id, user_id, status, total
    FROM orders
    WHERE total BETWEEN ? AND ?
      AND status IN (?, ?)
    """,
    (500.0, 2000.0, "paid", "shipped"),
)

# 11. Dynamic IN (?, ?, ...) helper for Python lists
target_cities = ["Pune", "Nagpur"]
placeholders = ",".join("?" for _ in target_cities)
run_query(
    "FILTER: Dynamic IN (...) from Python list",
    f"SELECT name, city FROM users WHERE city IN ({placeholders})",
    tuple(target_cities),
)

# 12. Pattern Matching: LIKE (case-insensitive ASCII, % = any chars, _ = 1 char) & ESCAPE
run_query(
    "FILTER: LIKE with ESCAPE literal underscore",
    """
    SELECT name, email
    FROM users
    WHERE email LIKE ? ESCAPE '\\'
    """,
    ("%\\_99@%",),
)

# 13. GLOB (Case-sensitive Unix wildcards: * and ?)
run_query(
    "FILTER: GLOB (Case-Sensitive)",
    "SELECT name FROM users WHERE name GLOB ?",
    ("A*",),
)

# 14. NULL Handling: IS NULL, IS NOT NULL, COALESCE
run_query(
    "FILTER: IS NULL & COALESCE fallback",
    """
    SELECT name, COALESCE(email, 'no-email@placeholder.com') AS contact_email
    FROM users
    WHERE email IS NULL OR manager_id IS NOT NULL
    """,
)

# 15. Correlated Subquery: EXISTS / NOT EXISTS
run_query(
    "FILTER: EXISTS (Users with at least one 'paid' order)",
    """
    SELECT u.id, u.name
    FROM users u
    WHERE EXISTS (
        SELECT 1 FROM orders o
        WHERE o.user_id = u.id AND o.status = ?
    )
    """,
    ("paid",),
)

# ==============================================================================
# PART C: AGGREGATIONS, SORTING, PAGINATION, SET OPS, CTEs & WINDOW FUNCTIONS
# ==============================================================================

# 16. GROUP BY + HAVING + Aggregate Functions + GROUP_CONCAT
run_query(
    "AGGREGATION: GROUP BY + HAVING",
    """
    SELECT
        u.name,
        COUNT(o.id) AS order_count,
        COALESCE(SUM(o.total), 0) AS total_spent,
        ROUND(AVG(o.total), 2) AS avg_order,
        GROUP_CONCAT(o.status, ', ') AS statuses
    FROM users u
    LEFT JOIN orders o ON u.id = o.user_id
    GROUP BY u.id, u.name
    HAVING total_spent > ?
    ORDER BY total_spent DESC
    """,
    (500.0,),
)

# 17. Sorting + Pagination (ORDER BY, NULLS LAST, LIMIT, OFFSET)
run_query(
    "PAGINATION: ORDER BY + NULLS LAST + LIMIT/OFFSET",
    """
    SELECT id, name, email
    FROM users
    ORDER BY email ASC NULLS LAST
    LIMIT ? OFFSET ?
    """,
    (3, 0),  # Page 1, 3 items per page
)

# 18. Set Operations: UNION, INTERSECT, EXCEPT
run_query(
    "SET OP: EXCEPT (Users who are NOT managers)",
    """
    SELECT id FROM users
    EXCEPT
    SELECT manager_id FROM users WHERE manager_id IS NOT NULL
    """,
)

# 19. CTE (Common Table Expression) + Window Function (RANK & Running Total)
run_query(
    "CTE + WINDOW FUNCTION: User Spend Rank & Running Total",
    """
    WITH valid_orders AS (
        SELECT id, user_id, total, created_at
        FROM orders
        WHERE status != 'cancelled' AND user_id IS NOT NULL
    )
    SELECT
        u.name,
        vo.created_at,
        vo.total,
        SUM(vo.total) OVER (PARTITION BY u.id ORDER BY vo.created_at) AS running_user_total,
        RANK() OVER (ORDER BY vo.total DESC) AS order_size_rank
    FROM valid_orders vo
    JOIN users u ON u.id = vo.user_id
    """,
)

# ==============================================================================
# PART D: SAFE DYNAMIC QUERY BUILDER (FOR API FILTER ENDPOINTS)
# ==============================================================================


def search_users(
    city: str | None = None, role: str | None = None, min_age: int | None = None
):
    clauses = []
    params = []

    if city is not None:
        clauses.append("city = ?")
        params.append(city)
    if role is not None:
        clauses.append("role = ?")
        params.append(role)
    if min_age is not None:
        clauses.append("age >= ?")
        params.append(min_age)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT id, name, city, role, age FROM users {where_sql} ORDER BY id ASC"
    run_query(
        f"DYNAMIC FILTER (city={city}, role={role}, min_age={min_age})",
        sql,
        tuple(params),
    )


search_users(city="Pune", min_age=25)
search_users(role="member")

conn.close()
