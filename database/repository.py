"""Map one account's SQL rows to the DSA objects used by the classroom app."""
import json
from decimal import Decimal
from finance import Finance

MONEY = ("amount", "target", "saved")


def decode(row):
    data = dict(row)
    data.pop("user_id")
    data.pop("seq",None)
    for key in ("date","deadline","paid"):
        if data.get(key) and not isinstance(data[key],str):
            data[key] = data[key].isoformat()
    for field in MONEY:
        if field in data:
            data[field] = Decimal(data[field]) / 100
    return data


def snapshot(value):
    if value is None:
        return None
    data = json.loads(value)
    data["amount"] = Decimal(data["amount"])
    return data


def load(sql, uid):
    account = sql.execute("SELECT * FROM users WHERE id=%s", (uid,)).fetchone()
    db = Finance()
    db.uid, db.name = uid, account["full_name"]
    db.next_id, db.next_bill, db.next_goal = (account[k] for k in ("next_id","next_bill","next_goal"))

    def records(table):
        # Table names come only from the fixed calls below.
        order = "month, category" if table=="budgets" else "seq"
        return sql.execute(f"SELECT * FROM {table} WHERE user_id=%s ORDER BY {order}", (uid,))

    for row in records("transactions"):
        db.transactions.append(decode(row))
    for row in records("goals"):
        db.goals.append(decode(row))
    for row in records("bills"):
        bill = decode(row)
        if bill["paid"]:
            db.paid.append(bill)
        else:
            db.bills.enqueue(bill)
    for row in records("budgets"):
        if row["month"] == db.month:
            if row["category"]:
                db.budgets[row["category"]] = decode(row)["amount"]
            else:
                db.monthly_budget = decode(row)["amount"]
    for row in records("activity"):
        db.activity.append((row["action"], row["transaction_id"]))
    for row in records("operations"):
        stack = db.undo if row["stack"] == "undo" else db.redo
        stack.push((snapshot(row["before_record"]), snapshot(row["after_record"])))
    db.refresh()
    return db


def save(sql, db, page):
    """Replace just the changed module in the caller's atomic transaction."""
    uid = db.uid
    sql.execute("UPDATE users SET next_id=%s,next_goal=%s,next_bill=%s WHERE id=%s",
                (db.next_id, db.next_goal, db.next_bill, uid))

    def replace(table, columns, rows):
        sql.execute(f"DELETE FROM {table} WHERE user_id=%s", (uid,))
        marks = ",".join("%s" for _ in columns)
        def values(row):
            return (uid, *(int(row[k]*100) if k in MONEY else row.get(k) for k in columns))
        sql.executemany(f"INSERT INTO {table}(user_id,{','.join(columns)}) VALUES (%s,{marks})",
                        map(values, rows))

    if page in ("transaction", "history", "activity"):
        replace("transactions", "id description category type amount date".split(), db.transactions.to_list())
        sql.execute("DELETE FROM activity WHERE user_id=%s", (uid,))
        sql.executemany("INSERT INTO activity(user_id,action,transaction_id) VALUES (%s,%s,%s)", ((uid,*a) for a in db.activity))
        sql.execute("DELETE FROM operations WHERE user_id=%s", (uid,))
        operations = []
        for label, stack in (("undo",db.undo), ("redo",db.redo)):
            for old, new in stack.items:
                operations.append(
                            (uid, label, old and json.dumps(old,default=str), new and json.dumps(new,default=str)))
        sql.executemany("INSERT INTO operations(user_id,stack,before_record,after_record) VALUES (%s,%s,%s,%s)", operations)
    elif page == "budget":
        sql.execute("DELETE FROM budgets WHERE user_id=%s AND month=%s", (uid,db.month))
        limits = dict(db.budgets)
        if db.monthly_budget:
            limits[""] = db.monthly_budget
        sql.executemany("INSERT INTO budgets(user_id,month,category,amount) VALUES (%s,%s,%s,%s)",
                        ((uid,db.month,c,int(v*100)) for c,v in limits.items()))
    elif page == "savings":
        replace("goals","id name category target saved deadline priority description".split(),db.goals.to_list())
    elif page == "reminders":
        replace("bills","id name category amount date description paid".split(), db.paid + db.bills.to_list())
