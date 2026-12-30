from datetime import date
from decimal import Decimal
from finance import CATEGORIES
from html import escape
from pathlib import Path
from math import cos, sin, pi
import calendar
import re
from actions import number, money
from dsa.dynamic_programming import budget_plan
from dsa.sliding_window import weekly_expenses
from dsa.sorting import bubble_sort

ROOT = Path(__file__).parent
def esc(value):
    return escape(str(value), quote=True)

def rows(items):
    return "".join("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in item) + "</tr>" for item in items)

def select_options(values):
    return "".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in values)

def button(action, label, cls="primary-btn", form=None):
    return f'<button class="{cls}" type="submit" name="action" value="{action}"' + (f' form="{form}"' if form else "") + f'>{label}</button>'

def form(action, body, **hidden):
    return '<form method="post" class="server-form">' + "".join(
        f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">' for k,v in {"action":action, **hidden}.items()) + body + "</form>"

def bar_chart(items):
    if not items:
        return "<p>No data available.</p>"
    maximum = max([v for _,v in items] + [1])
    return "".join(f'<p>{esc(k)} — {money(v)}</p><div class="server-meter"><span style="width:{100*v/maximum:.2f}%"></span></div>' for k,v in items)

class Page:
    """Populate the existing HTML elements by ID, with escaped text or HTML."""
    def __init__(self, name):
        self.html = (ROOT / "templates" / (name + ".html")).read_text(encoding="utf8")
        # Replace the JS-dependent mobile navigation with accessible CSS navigation.
        self.html = self.html.replace("</head>", '<link rel="stylesheet" href="/Static/css/server.css"></head>')
        self.put("currentDate", date.today().strftime("%A, %d %B %Y"))

    def put(self, id, value, raw=False):
        pattern = rf'(<([a-zA-Z0-9]+)\b[^>]*\bid="{id}"[^>]*>).*?(</\2>)'
        self.html = re.sub(pattern, lambda m: m[1] + (str(value) if raw else esc(value)) + m[3], self.html, count=1, flags=re.S)

    def content(self, **values):
        for id,value in values.items():
            self.put(id,value)

    def bind(self, ids, form_id=None):
        # Give existing controls a name and optionally attach to an external form.
        for id in ids:
            pattern = rf'<(input|select|textarea)\b([^>]*\bid="{id}"[^>]*)>'
            def repl(m):
                attrs = m[2]
                if not re.search(r'\bname=',attrs):
                    attrs += f' name="{id}"'
                if form_id:
                    attrs += f' form="{form_id}"'
                return "<"+m[1]+attrs+">"
            self.html = re.sub(pattern,repl,self.html,count=1)

    def form(self, id, action, fields):
        self.html = re.sub(rf'<form\b[^>]*\bid="{id}"[^>]*>', f'<form id="{id}" method="post"><input type="hidden" name="action" value="{action}">', self.html, count=1)
        self.bind(fields)

    def external(self, id, fields, method="post"):
        self.html = self.html.replace("</body>", f'<form id="{id}" method="{method}"></form></body>')
        self.bind(fields,id)

    def action(self, id, action, form_id):
        self.html = re.sub(rf'<button\b([^>]*\bid="{id}"[^>]*)>', lambda m:
            '<button ' + re.sub(r'\btype="[^"]*"', '', m[1]) +
            f' type="submit" name="action" value="{action}" form="{form_id}">',self.html,count=1)

    def insert_after(self, id, html):
        self.html = re.sub(rf'(<([a-zA-Z0-9]+)\b[^>]*\bid="{id}"[^>]*>.*?</\2>)',lambda m:m[1]+html,self.html,count=1,flags=re.S)

    def chart(self, id, items):
        self.html = re.sub(rf'<canvas\s+id="{id}"[^>]*></canvas>',lambda _:bar_chart(items),self.html)

    def finish(self):
        return self.html


def tx_row(t, actions=False, activity=False):
    values = [t["id"], t["description"], t["category"]]
    if not activity:
        values.append(t["date"])
    values += [t["type"].title(), money(t["amount"])]
    cells = "".join(f"<td>{esc(x)}</td>" for x in values)
    if actions:
        cells += '<td>' + f'<a href="history.html?edit={esc(t["id"])}">Edit</a> ' + form("delete",'<button class="reset-btn">Delete</button>',id=t["id"]) + "</td>"
    return "<tr>"+cells+"</tr>"


def render(db,name, q=None, message="", result=None):
    q = q or {}
    p = Page(name)
    tx = db.transactions.to_list()
    income, expense = db.totals()
    totals = db.expenses()
    goals = db.goals.to_list()
    saved = sum(g["saved"] for g in goals)
    target = sum(g["target"] for g in goals)
    p.html = re.sub(r"{{(name|first|initial|month|year|limit)}}", lambda m: esc({
        "name":db.name, "first":db.name.split()[0], "initial":db.name[0].upper(),
        "month":date.today().strftime("%B %Y"), "year":date.today().year,
        "limit":db.monthly_budget or ""}[m[1]]), p.html)
    if name == "dashboard":
        p.html=p.html.replace("Income received this month","Income received").replace("Expenses recorded this month","Expenses recorded").replace("Monthly financial overview","Financial overview")
        p.content(totalBalance=money(income-expense),totalIncome=money(income),totalExpenses=money(expense),totalSavings=money(saved))
        p.chart("incomeExpenseChart",[("Income",income),("Expenses",expense)])
        p.chart("expenseChart",list(totals.items()))
        p.html=re.sub(r'<tbody>.*?</tbody>',lambda _:"<tbody>"+"".join(tx_row(t) for t in bubble_sort(tx,key=lambda t:t["date"])[::-1][:5])+"</tbody>",p.html,count=1,flags=re.S)
        # Monthly budget and savings progress, using shared data.
        monthly = [t for t in tx if t["date"].startswith(str(date.today())[:7])]
        monthly_expense = db.totals(monthly)[1]
        p.content(dashboardBudgetSpent=money(monthly_expense),dashboardBudgetLimit="of "+money(db.monthly_budget),
                  dashboardBudgetUsed=f"{(monthly_expense/db.monthly_budget*100 if db.monthly_budget else 0):.1f}% used",
                  dashboardBudgetRemaining=money(db.monthly_budget-monthly_expense)+" remaining",
                  dashboardSaved=money(saved),dashboardTarget="of "+money(target),
                  dashboardSavingPercent=f"{saved/target*100 if target else 0:.1f}% achieved",
                  dashboardSavingRemaining=money(target-saved)+" remaining")
        p.html=p.html.replace('class="budget-progress"',f'class="budget-progress" style="width:{min(100,(monthly_expense/db.monthly_budget*100 if db.monthly_budget else 0))}%"').replace('class="saving-progress"',f'class="saving-progress" style="width:{min(100,saved/target*100) if target else 0}%"')
        if not db.monthly_budget:
            p.content(dashboardBudgetLimit="No limit set",dashboardBudgetUsed="",dashboardBudgetRemaining="")
    elif name == "transaction":
        p.form("transactionForm","add",["amount","category","date","description"])
        p.put("category",'<option value="">Select category</option>'+select_options(CATEGORIES),True)
        p.html=p.html.replace('id="date" name="date"',f'id="date" name="date" value="{date.today()}"')
        p.put("formMessage",message)
    elif name == "history":
        p.put("categoryFilter",'<option value="all">All Categories</option>'+select_options(CATEGORIES),True)
        lower = number(q["minAmount"],True) if q.get("minAmount") else 0
        upper = number(q["maxAmount"],True) if q.get("maxAmount") else Decimal("Infinity")
        items = [t for t in tx if lower <= t["amount"] <= upper]
        search=q.get("searchInput","").lower()
        items=[t for t in items if search in (t["id"]+" "+t["description"]+" "+t["category"]).lower()
            and q.get("typeFilter","all") in ("all",t["type"]) and q.get("categoryFilter","all") in ("all",t["category"])
            and (not q.get("startDate") or t["date"]>=q["startDate"]) and (not q.get("endDate") or t["date"]<=q["endDate"])]
        sort=q.get("sortFilter","newest")
        items=bubble_sort(items,key=lambda t:t["amount"] if sort in ("highest","lowest") else t["category"] if sort=="category" else t["date"])
        if sort in ("highest","newest"): items.reverse()
        p.content(totalTransactions=len(tx),totalIncome=money(income),totalExpenses=money(expense),recordCount=f"Showing {len(items)} transactions",filterMessage=message)
        p.put("transactionTable","".join(tx_row(t,True) for t in items) or '<tr><td colspan="7">No matching transactions.</td></tr>',True)
        p.external("filters",["searchInput","typeFilter","categoryFilter","sortFilter","startDate","endDate"],"get")
        p.insert_after("resetFilters",'<label>Minimum <input type="number" step=".01" min="0" name="minAmount" form="filters"></label><label>Maximum <input type="number" step=".01" min="0" name="maxAmount" form="filters"></label>'+button("filter","Apply Filters",form="filters")+' <a href="history.html">Clear</a>')
        p.html=re.sub(r'<button[^>]*id="resetFilters".*?</button>','',p.html,flags=re.S)
        edit=db.transactions.search(q.get("edit",""))
        if edit:
            inputs=f'<label>Description <input name="description" value="{esc(edit["description"])}"></label><label>Type <select name="type">{select_options([edit["type"],"income" if edit["type"]=="expense" else "expense"])}</select></label><label>Category <select name="category">{select_options([edit["category"]]+[c for c in CATEGORIES if c!=edit["category"]])}</select></label><label>Amount <input name="amount" type="number" min=".01" step=".01" value="{edit["amount"]}"></label><label>Date <input type="date" name="date" value="{edit["date"]}"></label><button class="primary-btn">Save</button>'
            p.html=p.html.replace('<section class="history-card">','<section class="history-card"><h3>Edit '+esc(edit["id"])+'</h3>'+form("edit",inputs,id=edit["id"]))
    elif name == "activity":
        p.external("ops",[])
        for id,action in [("undoBtn","undo"),("redoBtn","redo")]: p.action(id,action,"ops")
        p.content(totalActivities=len(db.activity),addedTransactions=sum(a=="Added" for a,_ in db.activity),undoAvailable=db.undo.size(),undoneOperations=db.redo.size(),actionMessage=message)
        p.external("activityFilterForm",["searchActivity","activityFilter"],"get")
        p.insert_after("activityFilter",button("filter","Apply",form="activityFilterForm"))
        acts=[(a,i) for a,i in db.activity[::-1] if q.get("activityFilter","all") in ("all",a) and q.get("searchActivity","").lower() in (a+" "+i).lower()]
        p.put("activityList","".join(f'<div class="activity-item">{esc(a)} — {esc(i)}</div>' for a,i in acts) or "No activity yet.",True)
        for id,stack in [("undoStack",db.undo),("redoStack",db.redo)]:
            p.put(id,"".join(f'<div class="stack-item">{esc((new or old)["id"])}</div>' for old,new in stack.items[::-1]) or "Empty",True)
        p.put("transactionBody","".join(tx_row(t,activity=True) for t in tx),True)
    elif name == "budget":
        monthly=[t for t in tx if t["date"].startswith(str(date.today())[:7])]
        expense=db.totals(monthly)[1]
        totals=db.expenses(monthly)
        pct=expense/db.monthly_budget*100 if db.monthly_budget else 0
        p.content(totalBudget=money(db.monthly_budget),totalSpent=money(expense),remainingBudget=money(db.monthly_budget-expense),budgetUtilization=f"{pct:.1f}%",monthlyStatus="Over budget" if pct>100 else "On track",overviewSpent=money(expense),overviewBudget="of "+money(db.monthly_budget),usedPercentage=f"{pct:.1f}% used",remainingAmount=money(db.monthly_budget-expense)+" remaining",categoryCount=len(db.budgets),monthlyMessage=message)
        p.html=p.html.replace('id="monthlyProgress"',f'id="monthlyProgress" style="width:{min(100,pct)}%"')
        if not db.monthly_budget:
            p.content(monthlyStatus="Set a monthly limit", remainingBudget="—", budgetUtilization="—", overviewBudget="No limit set", usedPercentage="", remainingAmount="")
        p.put("budgetCategory",'<option value="">Select category</option>'+select_options(CATEGORIES),True)
        p.form("monthlyBudgetForm","monthly",["monthlyBudget"])
        p.form("categoryBudgetForm","category",["budgetCategory","budgetAmount"])
        cards=[]
        for cat,limit in db.budgets.items():
            spent=totals.get(cat,0)
            cards.append(f'<div class="category-card"><h3>{esc(cat)}</h3><p>{money(spent)} / {money(limit)} · Remaining {money(limit-spent)}</p>{bar_chart([("Spent",spent),("Limit",limit)])}'+form("remove_budget",'<button class="secondary-btn">Delete</button>',category=cat)+'</div>')
        p.put("categoryBudgets","".join(cards) or "No category limits set.",True)
        p.put("budgetAlerts","".join(f'<p>{esc(c)}: over budget</p>' for c,v in db.budgets.items() if totals.get(c,0)>v) or "No category budget exceeded.",True)
        if db.budgets and db.monthly_budget:
            total, chosen = budget_plan(db.budgets,db.monthly_budget)
            plan = ", ".join(chosen) or "No full category fits"
            p.content(planSummary=f"{plan} · {money(total)} allocated · {money(db.monthly_budget-total)} unallocated")
    elif name == "savings":
        p.content(totalGoals=len(goals),totalTarget=money(target),totalSaved=money(saved),completedGoals=sum(g["saved"]>=g["target"] for g in goals),formMessage=message)
        p.form("goalForm","goal",["goalName","goalCategory","targetAmount","initialAmount","goalDeadline","goalPriority","goalDescription"])
        p.external("goalFilters",["goalFilter"],"get")
        p.insert_after("goalFilter",button("filter","Apply",form="goalFilters"))
        cards=[]
        for g in goals:
            status="completed" if g["saved"]>=g["target"] else "overdue" if g["deadline"]<str(date.today()) else "active"
            if q.get("goalFilter","all") not in ("all",status): continue
            cards.append(f'<div class="goal-card"><h3>{esc(g["name"])}</h3><p>{esc(g["category"])} · {esc(g["priority"])} · {status}</p><p>{money(g["saved"])} / {money(g["target"])}</p><p>Remaining {money(g["target"]-g["saved"])} · Due {esc(g["deadline"])} · {esc(g["description"])}</p>'+form("contribute",'<input name="amount" type="number" min=".01" step=".01" placeholder="Amount" required><button class="primary-btn">Add savings</button>',id=g["id"])+form("remove_goal",'<button class="secondary-btn">Delete</button>',id=g["id"])+"</div>")
        p.put("goalsContainer","".join(cards) or "<p>No savings goals yet.</p>",True)
    elif name == "reminders":
        bills=db.bills.to_list()
        p.content(pendingCount=len(bills),pendingAmount=money(sum(b["amount"] for b in bills)),paidCount=len(db.paid),paidAmount=money(sum(b["amount"] for b in db.paid)),queueSize=db.bills.size(),formMessage=message,nextBillName=bills[0]["name"] if bills else "No pending bills",nextBillDetails=money(bills[0]["amount"]) if bills else "")
        p.form("reminderForm","bill",["billName","billAmount","billCategory","dueDate","billDescription"])
        p.external("billOps",[])
        p.action("payNextBtn","pay","billOps")
        p.external("billFilters",["searchBill","statusFilter"],"get")
        p.insert_after("statusFilter",button("filter","Apply",form="billFilters"))
        pending=[]
        for i,b in enumerate(bills,1):
            days=(date.fromisoformat(b["date"])-date.today()).days
            status="Overdue" if days<0 else "Due Today" if days==0 else "Due Soon" if days<=3 else "Upcoming"
            if q.get("statusFilter","All") in ("All",status) and q.get("searchBill","").lower() in (b["name"]+" "+b["id"]).lower():
                pending.append([b["id"],b["name"]+" "+b["description"],b["category"],money(b["amount"]),b["date"],status,i])
        p.put("pendingBody",rows(pending),True)
        p.put("paidBody",rows([[b["id"],b["name"]+" "+b["description"],b["category"],money(b["amount"]),b["paid"],"Paid"] for b in db.paid]),True)
        p.put("queueContainer","".join(f'<div class="queue-item"><h4>{esc(b["name"])}</h4><p>{money(b["amount"])}</p></div>' for b in bills) or "Queue is empty.",True)
    elif name == "analysis":
        p.external("months",["monthFilter"],"get")
        p.insert_after("monthFilter",button("filter","Apply",form="months"))
        months = sorted({db.month} | {t["date"][:7] for t in tx},reverse=True)
        month = q.get("monthFilter",db.month)
        if month not in months: month=db.month
        p.put("monthFilter","".join(f'<option value="{m}" {"selected" if month==m else ""}>{date.fromisoformat(m+"-01"):%B %Y}</option>' for m in months),True)
        records=[t for t in tx if t["date"].startswith(month)]
        first = date.fromisoformat(month+"-01")
        end = date.today() if month==db.month else first.replace(day=calendar.monthrange(first.year,first.month)[1])
        inc,ex=db.totals(records); cats=db.expenses(records)
        ranking=bubble_sort(list(cats.items()),key=lambda item:item[1])[::-1]
        high=ranking[0] if ranking else ("-",0)
        n=sum(t["type"]=="expense" for t in records)
        p.content(totalExpenses=money(ex),highestCategory=high[0],highestAmount=money(high[1])+" spent",averageExpense=money(ex/n if n else 0),incomeSpent=f"{ex/inc*100 if inc else 0:.1f}%")
        p.chart("expenseChart",ranking); p.chart("categoryChart",ranking)
        p.chart("incomeExpenseChart",[("Income",inc),("Expenses",ex)])
        monthly_totals = [(m,db.totals([t for t in tx if t["date"].startswith(m)])[1]) for m in months if m<=month]
        p.chart("trendChart",monthly_totals[:6][::-1]+weekly_expenses(tx,end))
        p.put("categoryBreakdown",bar_chart(ranking),True)
        p.put("rankingBody",rows([[i,c,money(v),f"{v/ex*100:.1f}%","High" if v/ex>=Decimal("0.3") else "Normal"] for i,(c,v) in enumerate(ranking,1)]),True)
        p.put("spendingInsights",f"<p>Highest spending: {esc(high[0])}. Total: {money(ex)}.</p>",True)
    elif name == "algorithms":
        p.html=p.html.replace('id="searchGroup" hidden','id="searchGroup"')
        p.external("algorithmForm",["algorithmSelect","searchAmount"])
        p.external("treeForm",["treeAmount","traversalSelect"])
        p.external("hashForm",["hashSearch"])
        for id,action,formid in [("runBtn","run","algorithmForm"),("shuffleBtn","shuffle","algorithmForm"),("resetBtn","reset_array","algorithmForm"),("insertTreeBtn","insert_tree","treeForm"),("searchTreeBtn","search_tree","treeForm"),("traverseTreeBtn","traverse_tree","treeForm"),("resetTreeBtn","reset_tree","treeForm"),("hashSearchBtn","hash","hashForm")]: p.action(id,action,formid)
        current=result.get("array",db.array) if result else db.array
        maxval=max(current+[1])
        p.put("arrayContainer","".join(f'<div class="array-item"><span class="array-value">{v:g}</span><div class="array-bar" style="height:{max(4,v/maxval*150):.1f}px"></div><span class="array-index">{i}</span></div>' for i,v in enumerate(current)),True)
        # No JavaScript animations; report final result and timing.
        p.content(inputCount=len(current),uniqueCount=len(set(current)),algorithmDescription="Python executes the selected algorithm on the server.",timeComplexity="See comparison table below",spaceComplexity="",algorithmMessage=message)
        if result:
            p.content(**{k:v for k,v in result.items() if k!="array"})
        # Display tree as an indented hierarchy in the original visualization area.
        def tree_svg(node, x=450, y=30, offset=210, depth=0):
            if not node or depth>9: return ""
            s=""
            for child,direction in [(node.left,-1),(node.right,1)]:
                if child:
                    xx=x+offset*direction; yy=y+35
                    s+=f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="#94a3b8"/>'+tree_svg(child,xx,yy,max(offset/2,13),depth+1)
            return s+f'<circle cx="{x}" cy="{y}" r="16" fill="#2563eb"/><text x="{x}" y="{y+4}" text-anchor="middle" font-size="10" fill="white">{node.value:g}</text>'
        p.put("bstGraph",tree_svg(db.tree.root),True)
        h=db.hash_table()
        p.content(transactionCount=len(tx),hashCount=len(tx),bucketCount=len(h.buckets))
        p.put("hashTableContainer","".join(f'<p><strong>Bucket {i}:</strong> {esc(" → ".join(k for k,v in bucket) or "Empty")}</p>' for i,bucket in enumerate(h.buckets)),True)
    elif name == "graph":
        g=db.graph(); vertices=list(g.adjacency)
        p.external("graphForm",["startVertex"])
        p.put("startVertex",select_options(vertices),True)
        for id,action in [("bfsBtn","bfs"),("dfsBtn","dfs"),("resetBtn","reset_graph")]: p.action(id,action,"graphForm")
        p.content(vertexCount=len(vertices),edgeCount=sum(len(v) for v in g.adjacency.values())//2,totalExpenses=money(expense),selectedName="Finance",selectedAmount=money(income-expense),selectedDegree=len(g.adjacency["Finance"]),selectedType="Root",selectedConnections=", ".join(g.adjacency["Finance"]),traversalMessage=message)
        p.put("adjacencyList","".join(f'<p>{esc(k)} → {esc(", ".join(v))}</p>' for k,v in g.adjacency.items()),True)
        points={v:(450+310*cos(2*pi*i/len(vertices)),240+160*sin(2*pi*i/len(vertices))) for i,v in enumerate(vertices)}
        edges=""
        for v,neighbors in g.adjacency.items():
            for n in neighbors:
                if vertices.index(v)<vertices.index(n):
                    x,y=points[v]; xx,yy=points[n]
                    edges+=f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="#94a3b8" stroke-width="2"/>'
        for v,(x,y) in points.items():
            edges+=f'<circle cx="{x}" cy="{y}" r="35" fill="#2563eb"/><text x="{x}" y="{y+4}" text-anchor="middle" font-size="12" fill="white">{esc(v)}</text>'
        p.put("financeGraph",edges,True)
        p.content(visitedCount=f"Visited: 0 / {len(vertices)}")
        if result: p.content(**result)
    if message and name not in ("transaction","activity","history","budget","savings","reminders","algorithms","graph"):
        p.html=p.html.replace("</body>",f"<p>{esc(message)}</p></body>")
    if name=="history":
        for field in ("searchInput","minAmount","maxAmount","startDate","endDate"):
            if field in q:
                p.html=p.html.replace(f'name="{field}"',f'name="{field}" value="{esc(q[field])}"')
        for field in ("categoryFilter","sortFilter","typeFilter"):
            if field in q:
                p.html=re.sub(rf'(<select[^>]*id="{field}".*?<option value="{re.escape(esc(q[field]))}")',lambda m:m[1]+" selected",p.html,count=1,flags=re.S)
    return p.finish()


