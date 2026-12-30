# Complete and check each module

Use a fresh account. The amounts below are manual test inputs. No example records are installed.

| Done | Module and source files | What to try | Expected result |
| --- | --- | --- | --- |
| [ ] | Database · database/schema.sql and connection.py | Start the app and select the smartspend schema in Supabase Table Editor | Seven tables, including users and transactions |
| [ ] | Accounts · database/accounts.py and app.py | Register, sign out, then sign in | Your name appears and totals begin at zero |
| [ ] | Transactions · actions.py and dsa/linked_list.py | Enter salary income of 10000 and a Food expense of 750 dated today | Two distinct IDs and a balance of 9250 |
| [ ] | History · views.py and dsa/sorting.py | Set maximum amount to 800, then edit Food to 900 | Only the original expense passes the filter. After editing, balance becomes 9100 |
| [ ] | Activity · dsa/stack.py | Undo the edit, then redo it | The expense returns to 750, then 900 |
| [ ] | Budget · dsa/dynamic_programming.py | Set monthly limit 1500, Food limit 800 and Bills limit 700 | Food exceeds its limit by 100. The planner fits both allocations |
| [ ] | Savings · finance.py and actions.py | Create a goal of 2000 with 500 saved, then add 250 | Remaining target is 1250 |
| [ ] | Reminders · dsa/queue.py | Add water then gas. Mark the next bill paid | Water moves to paid history. Gas is first in line |
| [ ] | Analysis · dsa/sliding_window.py | Select the current month | Food leads at 900 and the latest seven-day total includes it |
| [ ] | Graph · dsa/graph.py | Start BFS and DFS at Finance | Both reach Salary and Food through their parent nodes |
| [ ] | Algorithms · dsa/searching.py and sorting.py | Run merge sort and binary search for 900 | Sorted amounts are 900 and 10000. Binary search reports index 0 |
| [ ] | Lookup · dsa/bst.py and hash_table.py | Search the tree for 900 and the hash table for the expense ID | Both find the expense |
| [ ] | Persistence · database/repository.py | Restart and sign in, then register a second account | The first account retains its records. The second starts empty |
| [ ] | Submission | Run the automated tests, review the proposal requirements and use a clean copy of the ZIP | No personal data, credentials or temporary files in the submitted package |

## Explain the data flow in class

When a form is submitted, app.py identifies the signed-in user. The repository reads that user's rows and builds the Python structures. The action changes a structure, then the repository commits the affected module. On the next page request, views.py builds the HTML using the stored data.

The linked list preserves history order. The stacks reverse or restore an edit. The queue processes bills in entry order. The hash table uses transaction IDs, while the tree stores distinct amounts. The graph connects categories to Income and Expenses. The weekly window drops the oldest day as each new day enters. The budget planner uses subset sum to find the largest combination of whole category limits within the monthly limit. It does not change the saved limits.
