# Invoice MCP Server

A small MCP server that lets AI assistants (Claude, Copilot Studio) check overdue invoices, summarize accounts, and log follow-up tasks — over Streamable HTTP, using the official MCP Python SDK v2 (`MCPServer`).

## Tools

| Tool | Type | What it does |
|---|---|---|
| `get_overdue_invoices(days)` | Read-only | Unpaid invoices more than `days` past due |
| `find_account(name)` | Read-only | Look up an account's id by part of its name |
| `get_accounts_by_region(region)` | Read-only | Accounts in a region (case-insensitive) |
| `summarize_account(account_id)` | Read-only | Contact, totals, overdue amount, recent tasks |
| `create_followup_task(account_id, note)` | Write | Logs a follow-up task |

## Design choices (talk about these in interviews)

- **Task-shaped tools, not raw SQL.** No `run_sql(query)` — the model can't write arbitrary queries.
- **Least privilege.** Read tools open the database in read-only mode; only the write tool can write.
- **Tool annotations.** Read tools are marked `read_only_hint`, so clients can treat them as safe and ask for confirmation before the write tool.
- **Parameterized queries + input validation.** No string-built SQL; bad input returns a clear error the model can correct.
- **Prompt-injection guard.** Server instructions tell the model that tool output is data, not commands.
- **Stateless Streamable HTTP.** Matches the 2026-07-28 MCP spec — any instance can serve any request, so it scales on serverless hosting.
- **API key auth** for remote hosting (swap for Entra ID / OAuth in production).

## Demo: one server, two AI clients

Claude Code and GitHub Copilot (VS Code, Agent mode) were both connected to the same local server at `http://127.0.0.1:8000/mcp`, and each was asked:

> Which accounts are more than 60 days overdue? Create a follow-up task for …

Both called `get_overdue_invoices(days=60)` and got the same answer. With freshly seeded data these numbers are always the same, because `seed_db.py` sets due dates relative to the day you run it:

| Account | Amount (PHP) | Days overdue |
|---|---|---|
| Pine Ridge Community | 30,000 | 120 |
| Lakeside HOA | 12,500 | 75 |
| Harbor View Condos | 9,800 | 65 |

Each client then called `create_followup_task`. Both tasks were confirmed by reading `invoices.db` directly, not just taken from the model's reply:

| Task | Written by | Account | Note the model wrote |
|---|---|---|---|
| #1 | Claude Code | Pine Ridge Community | "Call about invoice #4 (PHP 30,000.00, due 2026-08-18), now 120 days overdue. Confirm payment status and agree on a payment date." |
| #2 | GitHub Copilot | Lakeside HOA | "Follow up on invoice 1 for $12,500, 75 days overdue (due 2026-10-02)." |

### What the demo showed

- **Hints don't enforce; server code does.** Copilot wrote "$12,500" even though the server instructions say amounts are in PHP. Adding `"currency": "PHP"` to the read results and a line to the write tool's description wasn't enough: Copilot wrote "$9,800" in its next task. The fix that holds is a check in the server: `create_followup_task` now rejects any note containing "$" with an error telling the model to write amounts in PHP. The model reads the error and retries, the same way it recovers from `days=999`.
- **An agent will go around the server if it can.** While the server was stopped, Copilot answered by reading `invoices.db` and `seed_db.py` straight from the workspace. That skips the read-only connection, the input checks, and the task-shaped tools. Those protections only apply when the server is the *only* way to reach the data, so in production the database lives somewhere the agent can't open directly.
- **Check writes against the data.** A model saying "task created" is not proof. Read the database to confirm it.
- **Real clients find gaps that scripted tests miss.** Asked to create a task for Sunset Villas, Copilot couldn't find its id: the only way to look up a name was `get_overdue_invoices`, and Sunset Villas isn't overdue. Copilot asked for the id instead of guessing, and the gap was closed with a `find_account(name)` read tool.

---

## 1. Run it locally

**Windows (PowerShell):**
```powershell
cd invoice-mcp
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed_db.py
python server.py
```

**Mac / Linux:**
```bash
cd invoice-mcp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python seed_db.py
python server.py
```

Server runs at **http://127.0.0.1:8000/mcp**. Leave this terminal open.

## 2. Test it

**Option A — test script** (new terminal, venv activated):
```bash
python test_client.py
```

**Option B — MCP Inspector** (visual UI, needs Node.js):
```bash
npx @modelcontextprotocol/inspector
```
Set transport to **Streamable HTTP**, URL `http://127.0.0.1:8000/mcp`, click **Connect → Tools → List Tools**, then run each tool.

## 3. Connect to Claude Code and GitHub Copilot

```bash
claude mcp add --transport http invoices http://127.0.0.1:8000/mcp
```
Then ask Claude Code: *"Which accounts are more than 60 days overdue? Create a follow-up task for the biggest one."*

**GitHub Copilot (VS Code):** the repo includes `.vscode/mcp.json`, which points at the local server.
1. Open `.vscode/mcp.json` and click **Start** above `"invoices"`. It should change to **Running**.
2. In Copilot Chat, switch the mode from **Ask** to **Agent**. Ask mode can't call MCP tools.
3. Ask the same question. Approve `create_followup_task` when VS Code asks.

> If Copilot says *"The selected model is not available in this session"*, pick a model your Copilot plan includes from the model picker.

> Claude.ai / Claude Desktop **custom connectors** connect from Anthropic's cloud, so they need a public HTTPS URL — use the Azure deployment in step 5.

## 4. Push to GitHub

```bash
git init
git add .
git commit -m "Invoice MCP server"
git branch -M main
git remote add origin https://github.com/<your-username>/invoice-mcp.git
git push -u origin main
```

## 5. Deploy to Azure Container Apps

Needs the Azure CLI (`az`) and an Azure subscription.
```bash
az login
az containerapp up \
  --name invoice-mcp \
  --resource-group rg-invoice-mcp \
  --location southeastasia \
  --source . \
  --ingress external \
  --target-port 8000 \
  --env-vars MCP_API_KEY=<pick-a-long-random-key>
```
Your endpoint: `https://<app-url>/mcp`. Every request must send header `x-api-key: <your key>`.

> Demo note: the SQLite DB lives inside the container and resets on restart. Production would use Azure SQL with a managed identity.

## 6. Connect to Copilot Studio

1. Open your agent → make sure **Generative orchestration** is ON.
2. **Tools → Add a tool → Model Context Protocol** (MCP onboarding wizard).
3. Server URL: `https://<app-url>/mcp`
4. Authentication: **API key**, header name `x-api-key`, value = your key.
5. Add the server → the 5 tools appear automatically.
6. Test: *"Which accounts are 60+ days overdue?"* → check the **activity map** to see which tool ran.

## 7. Connect the same server to Claude

Claude → **Customize → Connectors → Add custom connector** → URL `https://<app-url>/mcp`.

**Same server, two AI clients** — that's the demo.

## Next steps (stretch)

- Swap API key for **Entra ID** auth
- Put **API Management** in front (rate limits, policies)
- Move data to **Azure SQL** with a **managed identity**
- Add a **GitHub Actions** workflow to redeploy on push
