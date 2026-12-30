"""Shared data and finance operations. One account per request."""
from dsa.linked_list import LinkedList
from dsa.stack import Stack
from dsa.queue import Queue
from dsa.bst import BST
from dsa.graph import Graph
from dsa.hash_table import HashTable
from datetime import date

CATEGORIES = ["Salary", "Freelancing", "Business", "Gift", "Food", "Transport",
              "Shopping", "Education", "Health", "Bills", "Entertainment", "Other"]


class Finance:
    def __init__(self):
        self.reset()

    def reset(self):
        self.transactions = LinkedList()
        self.undo = Stack()
        self.redo = Stack()
        self.activity = []
        self.bills = Queue()
        self.paid = []
        self.goals = LinkedList()
        self.month = date.today().isoformat()[:7]
        self.monthly_budget = 0
        self.budgets = {}
        self.next_id = self.next_bill = self.next_goal = 1
        self.refresh()

    def refresh(self):
        self.array = [t["amount"] for t in self.transactions.to_list()]
        self.reset_tree()

    def reset_tree(self):
        self.tree = BST()
        for amount in self.array:
            self.tree.insert(amount)

    def apply(self, old, new):
        if old is None:
            self.transactions.append(new)
        elif new is None:
            self.transactions.delete(old["id"])
        else:
            self.transactions.update(old["id"], new)

    def change(self, old, new):
        self.apply(old, new)
        operation = (old, new)
        self.undo.push(operation)
        self.redo = Stack()
        self.activity.append(("Added" if old is None else "Deleted" if new is None else "Updated",
                              (new or old)["id"]))

    def undo_last(self):
        operation = self.undo.pop()
        if operation is None:
            return "Nothing to undo."
        old, new = operation
        self.apply(new, old)
        self.redo.push(operation)
        self.activity.append(("Undone", (new or old)["id"]))
        return "Operation undone."

    def redo_last(self):
        operation = self.redo.pop()
        if operation is None:
            return "Nothing to redo."
        old, new = operation
        self.apply(old, new)
        self.undo.push(operation)
        self.activity.append(("Redone", (new or old)["id"]))
        return "Operation redone."

    def totals(self, records=None):
        if records is None:
            records = self.transactions.to_list()
        income = sum(t["amount"] for t in records if t["type"] == "income")
        expense = sum(t["amount"] for t in records if t["type"] == "expense")
        return income, expense

    def expenses(self, records=None):
        if records is None:
            records = self.transactions.to_list()
        result = {}
        for t in records:
            if t["type"] == "expense":
                result[t["category"]] = result.get(t["category"], 0) + t["amount"]
        return result

    def graph(self):
        graph = Graph()
        graph.add_edge("Finance", "Income")
        graph.add_edge("Finance", "Expenses")
        for t in self.transactions.to_list():
            graph.add_edge("Income" if t["type"] == "income" else "Expenses", t["category"])
        return graph

    def hash_table(self):
        table = HashTable()
        for t in self.transactions.to_list():
            table.insert(t["id"], t)
        return table
