from harness_lab.environment import Environment, evaluate, make_task, tables_match


def test_task_is_deterministic():
    assert make_task("revenue_per_customer", 3).tables == make_task("revenue_per_customer", 3).tables
    assert make_task("revenue_per_customer", 3).tables != make_task("revenue_per_customer", 4).tables


def test_reference_episode_succeeds():
    task = make_task("revenue_per_customer", 1)
    env = Environment(task)
    env.step("list_tables")
    assert env.step("execute_sql", task.reference_sql).ok
    env.step("submit_result")
    assert evaluate(env)


def test_wrong_query_fails_and_errors_are_raw():
    task = make_task("revenue_per_customer", 1)
    env = Environment(task)
    e = env.step("execute_sql", "SELECT customer_id, SUM(revenue) FROM orders GROUP BY customer_id")
    assert not e.ok and e.observation == "no such column: revenue"
    env.step("execute_sql", "SELECT customer_id, COUNT(amount) FROM orders GROUP BY customer_id")
    env.step("submit_result")
    assert not evaluate(env)


def test_submit_without_result_fails():
    env = Environment(make_task("revenue_per_customer", 1))
    assert not env.step("submit_result").ok
    assert env.done and not evaluate(env)


def test_database_is_read_only():
    env = Environment(make_task("revenue_per_customer", 1))
    for q in ["DELETE FROM orders", "DROP TABLE orders", "INSERT INTO orders VALUES (99, 1, 1)",
              "CREATE TABLE x (a)", "ATTACH DATABASE ':memory:' AS y"]:
        assert not env.step("execute_sql", q).ok, q
    assert env.step("execute_sql", "SELECT COUNT(*) FROM orders").ok


def test_tables_match():
    assert tables_match([(1, 150), (2, 70)], [(2, 70.0), (1, 150)])
    assert not tables_match([(1, 150)], [(1, 150), (1, 150)])
    assert not tables_match([(2, 70), (1, 150)], [(1, 150), (2, 70)], ordered=True)
