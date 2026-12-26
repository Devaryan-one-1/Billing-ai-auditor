# T01 · Close an independent usage period

A source operator submits usage, attests independent totals and gets a snapshot ID. The November fixture closes with **five unique events**. Replaying its final event, `e5`, leaves that count at five. [Ticket criteria](../../spec/tickets.md#t01) · [Worked fixture](../../spec/examples/retry-audit.json)

## Install and verify

Use PowerShell and CPython 3.12. Start in the repository root and keep the same shell open for the examples.

```powershell
Set-Location apps/service
python -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install -r requirements.lock
& $py -m pip check
& $py -m unittest discover -s tests -t . -v
```

`Set-Location` makes `apps/service` the working directory for the remaining commands. `python -m venv .venv` creates an isolated Python environment there. `$py` stores the full path to its interpreter, and PowerShell’s `&` runs that executable. In the install command, `-r requirements.lock` tells pip to read the pinned package versions from the file. `pip check` then checks that the installed packages satisfy their dependency requirements.

**How to read the test command**

| Part | What it does here |
|---|---|
| `& $py -m unittest` | Runs Python’s built-in test runner using the project environment. The module name is lowercase. |
| `discover` | Asks the runner to find tests automatically. Its default filename pattern is `test*.py`. |
| `-s tests` | Starts searching in `apps/service/tests`. Use `-s tests/unit` to search just the unit-test directory. |
| `-t .` | Sets the current directory, `apps/service`, as the top-level import directory. This lets Python import tests by names such as `tests.pipeline.test_usage_close`. |
| `-v` | Prints each test name and its result. The final `Ran … tests` and `OK` lines confirm how many ran and whether they passed. |

For an offline installation, prepare wheels on a connected machine with the same Python version, OS and architecture. Copy the wheel directory to the offline machine and use the second command in place of the install command above.

```powershell
& $py -m pip download --only-binary=:all: -r requirements.lock -d wheelhouse
& $py -m pip install --no-index --find-links ./wheelhouse -r requirements.lock
```

`--only-binary=:all:` requests prebuilt wheels for every package, and `-d wheelhouse` chooses their download directory. During installation, `--no-index` disables package-index lookups and `--find-links ./wheelhouse` tells pip where to find the saved wheels.

The default suite uses temporary SQLite databases and in-process API and worker calls. To run an individual layer, choose one command below.

```powershell
& $py -m unittest discover -s tests/unit -t . -v
# Check that callers use the evidence module's public interface.
& $py -m unittest tests.unit.test_boundary -v
# Exercise the usage pipeline from submission through period close.
& $py -m unittest tests.pipeline.test_usage_close -v
# Compare two close policies using the same fixture in separate databases.
& $py -m unittest tests.pipeline.test_policy_comparison -v
```

A dotted name after `unittest` selects a target directly. For example, `tests.pipeline.test_usage_close` names the module in `tests/pipeline/test_usage_close.py`. Append the test class and method to run just one scenario. This command checks that the five-event fixture closes and that redelivery preserves the count.

```powershell
& $py -m unittest tests.pipeline.test_usage_close.OfflineUsageTests.test_fixture_receipt_close_and_identical_replay -v
```

The PostgreSQL suite requires the PostgreSQL server tools and client library (`libpq`). Add your installation’s `bin` directory to `PATH`, then run as an ordinary OS user. This suite creates and stops its own cluster on loopback, migrates fresh databases and starts its own API and worker.

```powershell
$env:AUDITOR_TEST_PG_BIN = Split-Path (Get-Command postgres -ErrorAction Stop).Source
& $py -m unittest tests.postgres_acceptance -v
```

`Get-Command postgres` locates the server executable, and `Split-Path` takes its containing directory. The suite reads that directory from `AUDITOR_TEST_PG_BIN`. Selecting `tests.postgres_acceptance` explicitly runs `tests/postgres_acceptance.py`, whose filename falls outside the default discovery pattern.

## Run the API and worker locally

**Database.** Use a dedicated local development instance. If you already have one running, set `PGHOST` and `PGPORT` to its address and continue to database creation. To start a fresh demo cluster, run this block once with a free port. Keep the administrator password entered at the `initdb` prompt.

```powershell
$env:PGHOST = '127.0.0.1'
$env:PGPORT = '55432'
$pgData = Join-Path $env:TEMP ("auditor-t01-" + [guid]::NewGuid())
initdb -D $pgData -U postgres -A scram-sha-256 -W --encoding=UTF8 --locale=C
if ($LASTEXITCODE) { throw 'Cluster initialisation failed' }
$postgres = Start-Process (Get-Command postgres).Source -ArgumentList '-D',("`"$pgData`""),'-h','127.0.0.1','-p',$env:PGPORT -WindowStyle Hidden -PassThru
$deadline = (Get-Date).AddSeconds(30)
do {
    if ($postgres.HasExited) { throw 'PostgreSQL exited during startup' }
    pg_isready -q
    if ($LASTEXITCODE -eq 0) { break }
    if ((Get-Date) -ge $deadline) { throw 'PostgreSQL did not become ready' }
    Start-Sleep -Milliseconds 250
} while ($true)
```

`initdb -D` creates the cluster in the directory held in `$pgData`. `-U postgres` names its administrator, `-A scram-sha-256` selects password authentication, and `-W` prompts for the administrator password. At server startup, `-h 127.0.0.1` binds the server to this machine and `-p` selects the port. `pg_isready -q` checks readiness quietly. PowerShell reads the command’s exit code from `$LASTEXITCODE`.

**Create and migrate.** Run these commands once on the empty development instance. `createuser` prompts for a new password for `auditor_runtime`. Save it for the service session. PostgreSQL client tools can read the administrator credential from the local password file or prompt for it. Psycopg uses the password file or `PGPASSWORD`.

```powershell
createdb -U postgres auditor_t01
if ($LASTEXITCODE) { throw 'Database creation failed' }
createuser -U postgres --login --no-superuser --no-createdb --no-createrole --pwprompt auditor_runtime
if ($LASTEXITCODE) { throw 'Runtime role creation failed' }
$env:PGPASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'PostgreSQL administrator password' -AsSecureString)).Password
$env:AUDITOR_MIGRATION_URL = 'dbname=auditor_t01 user=postgres'
try {
    & $py -m auditor.migrate
    if ($LASTEXITCODE) { throw 'Migration failed' }
} finally {
    Remove-Item Env:AUDITOR_MIGRATION_URL, Env:PGPASSWORD -ErrorAction SilentlyContinue
}
```

In `createdb -U postgres auditor_t01`, `postgres` is the login used to create the database and `auditor_t01` is the new database name. In `createuser`, `--login` lets the runtime role connect, the three `--no-…` flags withhold administrative privileges, and `--pwprompt` asks for that role’s password. `-m auditor.migrate` runs the project’s migration module against `AUDITOR_MIGRATION_URL`. The `finally` block clears the administrator connection settings even if migration fails.

**Start the processes.** Use the same database host and port when returning to an existing demo. The source registration supplies the workspace, account, mode, source, producer, partitions and meter mappings. Both processes inherit the same token from this shell. [Example source registration](sources.example.json)

```powershell
$env:PGPASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'auditor_runtime password' -AsSecureString)).Password
$env:AUDITOR_DATABASE_URL = 'dbname=auditor_t01 user=auditor_runtime'
$env:AUDITOR_SOURCES = (Resolve-Path sources.example.json).Path
$env:AUDITOR_DEMO_TOKEN = & $py -c "import secrets; print(secrets.token_urlsafe(32))"
$apiPort = 8000
$base = "http://127.0.0.1:$apiPort"
$api = Start-Process $py -ArgumentList '-m','uvicorn','auditor.api:app_factory','--factory','--host','127.0.0.1','--port',$apiPort -WindowStyle Hidden -PassThru
$worker = Start-Process $py -ArgumentList '-m','auditor.worker' -WindowStyle Hidden -PassThru
$deadline = (Get-Date).AddSeconds(30)
do {
    if ($api.HasExited -or $worker.HasExited) { throw 'API or worker exited during startup' }
    try { $null = Invoke-RestMethod "$base/openapi.json" -TimeoutSec 2; break } catch {
        if ((Get-Date) -ge $deadline) { throw }
        Start-Sleep -Milliseconds 250
    }
} while ($true)
```

`Start-Process` launches each process in the background here. `-PassThru` returns the process objects saved in `$api` and `$worker` for shutdown. In the API command, `auditor.api:app_factory` identifies the Python module and function, and `--factory` tells Uvicorn to call that function to construct the app. The readiness loop requests `/openapi.json` until the API responds or the deadline expires.

The walkthrough uses a continuous worker. For a single worker step in a separate configured session, run `& $py -m auditor.worker --once`. It processes up to one queued receipt per source.

## Submit, close and replay the fixture

Run these blocks in order in the service shell. The first builds the two deliveries and the manifest from the checked-in fixture. PowerShell’s `@'` and `'@` delimit the multiline Python script. The pipe sends it to `& $py -`, where the final dash tells Python to read the script from standard input. Its four output lines become the batch, the producer’s attestation, the single-event replay and the URL query for the period.

```powershell
$payloads = @'
import json
from pathlib import Path
from urllib.parse import urlencode

fixture = json.loads(Path("../../spec/examples/retry-audit.json").read_text(encoding="utf-8"))
events = [fixture["event_defaults"] | row for row in fixture["events"]]
interval = {key: fixture["scope"][key] for key in ("start", "end_exclusive")}
manifest = {key: fixture["manifest"][key] for key in ("source_id", "partitions", "closed_through_exclusive")}
print(json.dumps({"events": events}))
print(json.dumps(manifest | interval))
print(json.dumps({"events": [next(row for row in events if row["event_id"] == "e5")]}))
print(urlencode(interval))
'@ | & $py -
if ($LASTEXITCODE) { throw 'Fixture preparation failed' }
$batch, $attestation, $replay, $intervalQuery = $payloads
$auth = @{ Authorization = "Bearer $env:AUDITOR_DEMO_TOKEN" }
$run = [guid]::NewGuid().ToString()

function Submit-Usage($path, $body, $key) {
    Invoke-RestMethod -Method Post -Uri "$base/v1/usage/$path" -ContentType 'application/json' -Body $body -Headers ($auth + @{ 'Idempotency-Key' = $key })
}
function Wait-UsageJob($receipt) {
    $until = (Get-Date).AddSeconds(30)
    do {
        $job = Invoke-RestMethod "$base/v1/jobs/$($receipt.job_id)" -Headers $auth
        if ($job.state -eq 'succeeded') { return $job.result }
        if ($job.state -in 'partial','failed') { throw ($job | ConvertTo-Json -Depth 8) }
        Start-Sleep -Milliseconds 200
    } while ((Get-Date) -lt $until)
    throw "Timed out waiting for job $($receipt.job_id)"
}
```

```powershell
$receipt = Submit-Usage batches $batch "$run-batch"
$receipt | ConvertTo-Json                       # HTTP 202 response contains job_id
Wait-UsageJob $receipt | ConvertTo-Json          # Fresh source: accepted 5, identical 0, conflicting 0

$closed = Wait-UsageJob (Submit-Usage manifests $attestation "$run-manifest")
$closed | ConvertTo-Json                         # state closed, unique_rows 5, snapshot_id

Wait-UsageJob (Submit-Usage batches $replay "$run-replay") | ConvertTo-Json  # accepted 0, identical 1
$period = Invoke-RestMethod "$base/v1/usage/period?$intervalQuery" -Headers $auth
$period | ConvertTo-Json
if ($period.state -ne 'closed' -or $period.unique_rows -ne 5 -or $period.snapshot_id -ne $closed.snapshot_id) {
    throw 'Replay changed the closed snapshot'
}
```

`Submit-Usage` sends a JSON body with the source token and a submission key. HTTP 202 means the API queued the request. `Wait-UsageJob` polls the returned job ID for the worker’s result. The final GET reads the current period, and the `if` check compares its count and snapshot ID with the original close. Piping a result to `ConvertTo-Json` displays its fields in the shell.

Reusing a submission key with the same body returns the original receipt for seven days. A different body under that key returns HTTP 409. Repeating the walkthrough with fresh keys on the same demo database reports five identical rows on its first submission.

**Stop the demo** from the shell that launched it. Run the last line only for a cluster created by the optional `initdb` block.

```powershell
Stop-Process -InputObject $api,$worker
Remove-Item Env:PGPASSWORD, Env:AUDITOR_DEMO_TOKEN -ErrorAction SilentlyContinue
if ($pgData) { pg_ctl -D $pgData -m fast -w stop }
```

`Stop-Process` targets the two saved process objects. `Remove-Item Env:…` clears the credentials from this shell. In `pg_ctl`, `-D` selects the demo cluster, `-m fast` disconnects clients and rolls back active transactions, and `-w` waits for shutdown to finish.

## Acceptance coverage

| Scenario | Evidence supplied by T01 |
|---|---|
| A01 · Fixture replay | Five executions survive delivery and replay, including the failed attempt. The walkthrough redelivers `e5`. |
| A02 · Required identity | A task row missing its logical operation ID fails validation with its row index and field. |
| A03 · Completeness | A missing manifest leaves the period incomplete. Attested zero and a failed control total have distinct outcomes. |
| A04 · Period boundary | An event at the exclusive end belongs to the next interval. |
| A06 · Conflicting event | A conflicting ID preserves the first observation, blocks the affected periods after restart and leaves the prior snapshot available. |
| A12 · Source isolation | A token is bound to its source. Tenant-scoped reads and PostgreSQL row-level security protect jobs and evidence with colliding external IDs. |

These checks cover the usage inputs to the numbered scenarios. T02 owns invoice comparison, pricing and retry attribution. T11 owns the Docker and GitHub Actions release demonstration. [Ticket ownership](../../spec/tickets.md) · [Full acceptance cases](../../spec/07-delivery.md)

For downstream replay, use `Evidence.period(...)` to select a complete snapshot, `job(...)` for the attested manifest and producer, and `snapshot_events(...)` for its pinned rows. A later conflicting delivery can reopen the current period while the earlier snapshot remains available.

**Verified 2026-12-26** with 26 offline checks and 12 PostgreSQL acceptance checks. [Pipeline tests](tests/pipeline/test_usage_close.py) · [Native database checks](tests/postgres_acceptance.py) · [Project handoff](../../status.md)
