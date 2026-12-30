from datetime import date
from decimal import Decimal
from finance import CATEGORIES
import re
from time import perf_counter
import random
from dsa.sorting import bubble_sort, selection_sort, insertion_sort, merge_sort
from dsa.searching import linear_search, binary_search

SORTS = {"bubble": bubble_sort, "selection": selection_sort, "insertion": insertion_sort, "merge": merge_sort}


def money(value):
    return f"Rs. {value:,.2f}".removesuffix(".00")

def number(value, allow_zero=False):
    if not re.fullmatch(r"(?:[0-9]{1,12}(?:[.][0-9]{0,2})?|[.][0-9]{1,2})", value.strip()):
        raise ValueError("Use a valid amount with up to two decimal places.")
    amount = Decimal(value)
    if not allow_zero and not amount:
        raise ValueError("Amount must be positive.")
    return amount

def transaction(f, id):
    kind=f["type"]
    if kind not in ("income","expense") or f["category"] not in CATEGORIES: raise ValueError("Invalid category or type.")
    return dict(id=id,type=kind,category=f["category"],amount=number(f["amount"]),date=date.fromisoformat(f["date"]).isoformat(),description=f.get("description","")[:250])


def handle_action(db,name,f):
    action=f.get("action","")
    result=None
    msg="Saved."
    if action=="add" and name=="transaction":
        t=transaction(f,f"TXN{db.next_id:03}"); db.next_id+=1; db.change(None,t); msg="Transaction added."
    elif action in ("edit","delete") and name=="history":
        old=db.transactions.search(f["id"])
        if old is None: raise ValueError("Transaction not found.")
        db.change(old,transaction(f,old["id"]) if action=="edit" else None)
    elif name=="activity":
        if action=="undo": msg=db.undo_last()
        elif action=="redo": msg=db.redo_last()

    elif name=="budget":
        if action=="monthly": db.monthly_budget=number(f["monthlyBudget"])
        elif action=="category" and f["budgetCategory"] in CATEGORIES: db.budgets[f["budgetCategory"]]=number(f["budgetAmount"])
        elif action=="remove_budget": db.budgets.pop(f["category"],None)
    elif name=="savings":
        if action=="goal":
            g=dict(id=f"GOAL{db.next_goal}",name=f["goalName"][:60],category=f["goalCategory"],target=number(f["targetAmount"]),saved=number(f["initialAmount"],True),deadline=date.fromisoformat(f["goalDeadline"]).isoformat(),priority=f["goalPriority"],description=f.get("goalDescription","")[:500])
            if g["saved"] > g["target"]: raise ValueError("Savings exceed the target.")
            db.next_goal+=1; db.goals.append(g)
        elif action=="contribute":
            g=db.goals.search(f["id"])
            if g is None: raise ValueError("Goal not found.")
            amount = number(f["amount"])
            if amount + g["saved"] > g["target"]: raise ValueError("Savings exceed the target.")
            g["saved"] += amount
        elif action=="remove_goal": db.goals.delete(f["id"])
    elif name=="reminders":
        if action=="bill":
            b=dict(id=f"BILL{db.next_bill:03}",name=f["billName"][:80],category=f["billCategory"],amount=number(f["billAmount"]),description=f.get("billDescription","")[:500],date=date.fromisoformat(f["dueDate"]).isoformat())
            db.next_bill+=1; db.bills.enqueue(b)
        elif action=="pay":
            b=db.bills.dequeue()
            if b is None: return "No bill in queue.",None
            b["paid"]=str(date.today()); db.paid.append(b); msg="Marked next bill as paid."

    elif name=="algorithms":
        if action=="run":
            alg=f.get("algorithmSelect","bubble")
            start=perf_counter()
            arr=list(db.array)
            if alg in SORTS:
                arr=SORTS[alg](arr); answer="Sorted"
            elif alg in ("linear","binary"):
                target=number(f["searchAmount"],True)
                if alg=="binary": arr=merge_sort(arr)
                index=(binary_search if alg=="binary" else linear_search)(arr,target)
                answer=f"Found at index {index}" if index!=-1 else "Not found"
            else: raise ValueError("Unknown algorithm.")
            elapsed=(perf_counter()-start)*1000
            result=dict(array=arr,algorithmName=alg.title()+(" Sort" if alg in SORTS else " Search"),algorithmResult=answer,executionTime=f"{elapsed:.3f} ms",operationLog=f"Input: {list(map(str,db.array))} → Output: {list(map(str,arr))}. {answer}")
            msg=answer
        elif action=="shuffle": random.shuffle(db.array); msg="Data shuffled."
        elif action=="reset_array": db.array=[t["amount"] for t in db.transactions.to_list()]; msg="Array reset."
        elif action=="insert_tree":
            db.tree.insert(number(f["treeAmount"])); result={"treeResult":"Inserted (duplicates ignored)."}
        elif action=="search_tree":
            result={"treeResult":"Found" if db.tree.search(number(f["treeAmount"])) else "Not found"}
        elif action=="traverse_tree":
            result={"treeResult":str(db.tree.traverse(f.get("traversalSelect","inorder")))}
        elif action=="reset_tree": db.reset_tree(); result={"treeResult":"Tree reset."}
        elif action=="hash":
            t=db.hash_table().search(f.get("hashSearch","").upper().strip())
            result={"hashResult":f'{t["id"]}: {t["description"]} — {money(t["amount"])}' if t else "Not found"}
    elif name=="graph":
        g=db.graph()
        if action in ("bfs","dfs"):
            path=(g.bfs if action=="bfs" else g.dfs)(f.get("startVertex","Finance"))
            result=dict(traversalPath=" → ".join(path),visitedCount=f"Visited: {len(path)} / {len(g.adjacency)}",resultTitle=action.upper()+" Result")
            msg="Traversal complete."
    return msg,result


