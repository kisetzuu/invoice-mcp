# Invoice MCP Server

A small MCP server that lets AI assistants (Claude, Copilot Studio) check overdue invoices, summarize accounts, and log follow-up tasks — over Streamable HTTP, using the official MCP Python SDK v2 (`MCPServer`).

## Tools

| Tool | Type | What it does |
|---|---|---|
| `get_overdue_invoices(days)` | Read-only | Unpaid invoices more than `days` past due |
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

## 3. Connect to Claude Code

```bash
claude mcp add --transport http invoices http://127.0.0.1:8000/mcp
```
Then ask Claude Code: *"Which accounts are more than 60 days overdue? Create a follow-up task for the biggest one."*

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
5. Add the server → the 3 tools appear automatically.
6. Test: *"Which accounts are 60+ days overdue?"* → check the **activity map** to see which tool ran.

## 7. Connect the same server to Claude

Claude → **Customize → Connectors → Add custom connector** → URL `https://<app-url>/mcp`.

**Same server, two AI clients** — that's the demo.

## Next steps (stretch)

- Swap API key for **Entra ID** auth
- Put **API Management** in front (rate limits, policies)
- Move data to **Azure SQL** with a **managed identity**
- Add a **GitHub Actions** workflow to redeploy on push
