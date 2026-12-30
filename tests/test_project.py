"""Run from SmartSpend with python -m unittest discover -v."""
import tempfile
import threading
import unittest
from datetime import date, timedelta
from pathlib import Path
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor
from urllib.error import HTTPError

from app import create_server, Handler, PAGES
from tests.offline import connect, initialize
from unittest.mock import patch
from database.connection import parse_pooler
from dsa.sliding_window import weekly_expenses
from actions import SORTS


class ProjectTests(unittest.TestCase):
    def setUp(self):
        mock = patch.multiple("app", connect=connect, initialize=initialize)
        mock.start()
        self.addCleanup(mock.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "test.db"
        self.start()
        self.addCleanup(self.stop)
        self.signup("first")

    def start(self):
        self.server = create_server(0,self.path)
        self.server.RequestHandlerClass = type("Quiet", (Handler,), {"log_message": lambda *args: None})
        self.thread = threading.Thread(target=self.server.serve_forever,args=(0.02,),daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/"
        self.browser = build_opener(HTTPCookieProcessor(CookieJar()))

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def page(self,path,**fields):
        body = urlencode(fields).encode() if fields else None
        with self.browser.open(self.url+path,body,timeout=5) as response:
            return response.read().decode()

    def signup(self,name):
        html = self.page("signup.html",FullName=name,UserName=name,Email=name+"@example.org",
                         Password="temporary",ConfirmPassword="temporary")
        self.assertIn("Welcome back, "+name,html)

    def add(self,amount="125.30",description="Lunch"):
        return self.page("transaction.html",action="add",type="expense",amount=amount,
                         category="Food",date=str(date.today()),description=description)

    def test_pages_and_static(self):
        for page in PAGES:
            html = self.page(page+".html")
            self.assertIn("</html>",html)
            self.assertNotIn("{{",html)
        self.assertIn("sidebar",self.page("Static/css/layout.css"))
        with self.assertRaises(HTTPError):
            self.page("database/smartspend.db")

    def test_restart_and_account_isolation(self):
        self.add()
        self.stop()
        self.start()
        self.assertIn("Sign In",self.page("dashboard.html"))
        self.assertIn("Incorrect", self.page("signin.html",Email="first@example.org",Password="wrong"))
        self.assertIn("Lunch",self.page("signin.html",Email="first@example.org",Password="temporary"))
        self.page("logout")
        self.signup("second")
        self.assertNotIn("Lunch",self.page("history.html"))
        self.add("7.20","Bus")
        with connect(self.path) as sql:
            self.assertEqual([r[0] for r in sql.execute("SELECT amount FROM transactions ORDER BY user_id")],[12530,720])

    def test_history_and_stacks(self):
        self.add()
        self.assertIn("Lunch",self.page("history.html?minAmount=125&maxAmount=126"))
        self.assertNotIn("Lunch",self.page("history.html?minAmount=126"))
        self.assertIn("Edit TXN001",self.page("history.html?edit=TXN001"))
        self.page("history.html",action="edit",id="TXN001",amount="9.90",category="Food",
                  type="expense",description="Tea",date=str(date.today()))
        self.page("history.html",action="delete",id="TXN001")
        self.assertIn("Tea",self.page("activity.html",action="undo"))
        self.assertIn("Lunch",self.page("activity.html",action="undo"))
        self.assertIn("Tea",self.page("activity.html",action="redo"))
        self.page("activity.html",action="redo")
        self.assertNotIn("Tea",self.page("history.html"))

    def test_budget_and_analysis(self):
        self.add()
        self.assertIn("Over budget",self.page("budget.html",action="monthly",monthlyBudget="100"))
        self.assertIn("Food: over budget",self.page("budget.html",action="category",budgetCategory="Food",budgetAmount="10"))
        self.assertIn("125.30",self.page("analysis.html"))
        self.assertIn("125.3% used",self.page("dashboard.html"))

    def test_goals_and_queue(self):
        self.page("savings.html",action="goal",goalName="Trip",goalCategory="Travel",
                  targetAmount="20",initialAmount="1",goalPriority="Low",goalDeadline=str(date.today()))
        self.assertIn("Remaining Rs. 9",self.page("savings.html",action="contribute",id="GOAL1",amount="10"))
        for name in ("Water","Gas"):
            self.page("reminders.html",action="bill",billName=name,billCategory=name,
                      billAmount="50",dueDate=str(date.today()))
        self.assertIn('id="nextBillName">Gas',self.page("reminders.html",action="pay"))
        self.assertIn('id="paidBody"><tr><td>BILL001',self.page("reminders.html"))

    def test_algorithms_and_graph(self):
        self.add()
        for algorithm in SORTS:
            self.assertEqual(SORTS[algorithm]([4,2,4,1]),[1,2,4,4])
            self.assertIn("Sorted",self.page("algorithms.html",action="run",algorithmSelect=algorithm))
        self.assertIn("Found at index 0",self.page("algorithms.html",action="run",algorithmSelect="binary",searchAmount="125.3"))
        self.assertIn("TXN001: Lunch",self.page("algorithms.html",action="hash",hashSearch="TXN001"))
        self.assertIn("Found",self.page("algorithms.html",action="search_tree",treeAmount="125.3"))
        for action in ("bfs","dfs"):
            self.assertIn("Expenses → Food",self.page("graph.html",action=action,startVertex="Finance"))

    def test_validation(self):
        for value in ("-1","0","NaN","1.005"):
            self.assertIn("Check your input",self.add(value))
        self.add("0.01","<b>test</b>")
        self.assertIn("&lt;b&gt;test&lt;/b&gt;",self.page("dashboard.html"))
        with connect(self.path) as sql:
            self.assertEqual(sql.execute("SELECT SUM(amount) FROM transactions").fetchone()[0],1)

    def test_planner(self):
        from dsa.dynamic_programming import budget_plan
        self.assertEqual(budget_plan({"Food":8,"Travel":6,"Bills":4},10),(10,("Travel","Bills")))
        self.assertEqual(budget_plan({"Food":8},7),(0,()))

    def test_weekly_windows(self):
        today = date.today()
        rows = [dict(type="expense",amount=i,date=str(today-timedelta(days=i))) for i in range(15)]
        self.assertEqual([n for _,n in weekly_expenses(rows,today)], [70,21])

class PoolerTests(unittest.TestCase):
    def test_pooler(self):
        uri = "postgresql://postgres.example:[YOUR-PASSWORD]@aws-0-region.pooler.supabase.com:5432/postgres"
        config = parse_pooler(uri)
        self.assertEqual(config["user"],"postgres.example")
        self.assertNotIn("password",config)
        with self.assertRaises(ValueError):
            parse_pooler(uri.replace("5432","6543"))

    def test_date_mapping(self):
        from database.repository import decode
        today = date.today()
        self.assertEqual(decode(dict(user_id=4,seq=1,date=today,paid=None,amount=12500)),
                         dict(date=str(today),paid=None,amount=125))
