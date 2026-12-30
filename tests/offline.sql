PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY,
 full_name TEXT NOT NULL, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
 email TEXT NOT NULL UNIQUE COLLATE NOCASE, salt BLOB NOT NULL, password_hash BLOB NOT NULL,
 next_id INTEGER NOT NULL DEFAULT 1, next_goal INTEGER NOT NULL DEFAULT 1,
 next_bill INTEGER NOT NULL DEFAULT 1
);
-- All monetary columns are integer paisa. IDs are local to each account.
CREATE TABLE IF NOT EXISTS transactions (
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 id TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL,
 type TEXT NOT NULL CHECK(type IN ('income','expense')),
 amount INTEGER NOT NULL CHECK(amount>0), date TEXT NOT NULL,
 PRIMARY KEY(user_id,id)
);
CREATE INDEX IF NOT EXISTS by_date ON transactions(user_id,date);
CREATE TABLE IF NOT EXISTS budgets (
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 month TEXT NOT NULL, category TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0),
 PRIMARY KEY(user_id,month,category)
);
CREATE TABLE IF NOT EXISTS goals (
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 id TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL,
 target INTEGER NOT NULL CHECK(target>0), saved INTEGER NOT NULL CHECK(saved>=0),
 deadline TEXT NOT NULL, priority TEXT NOT NULL, description TEXT NOT NULL,
 PRIMARY KEY(user_id,id)
);
CREATE TABLE IF NOT EXISTS bills (
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 id TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL,
 amount INTEGER NOT NULL CHECK(amount>0), date TEXT NOT NULL,
 description TEXT NOT NULL, paid TEXT, PRIMARY KEY(user_id,id)
);
CREATE TABLE IF NOT EXISTS activity (
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 action TEXT NOT NULL, transaction_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS operations (
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 stack TEXT NOT NULL CHECK(stack IN ('undo','redo')),
 before_record TEXT, after_record TEXT
);
