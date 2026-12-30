-- Read-only checks for the Supabase SQL Editor.
SELECT tablename, rowsecurity FROM pg_catalog.pg_tables
WHERE schemaname='smartspend' ORDER BY tablename;
SELECT count(*) AS smartspend_accounts FROM smartspend.users;
SELECT count(*) AS saved_transactions FROM smartspend.transactions;
