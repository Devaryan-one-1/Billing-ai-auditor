# T01 · Close an independent usage period

A source operator submits usage, attests independent totals and gets a snapshot ID. The November fixture closes with **five unique events**. Replaying its final event, `e5`, leaves that count at five. [Ticket criteria](../../spec/tickets.md#t01) · [Worked fixture](../../spec/examples/retry-audit.json)

**Term legend** · [Billing and usage](#billing-and-usage) · [API and worker](#api-and-worker) · [Database and access](#database-and-access) · [Commands and testing](#commands-and-testing)

[Follow the T01 code from the first request to snapshot replay](T01-code-walkthrough.md).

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

## Term legend

### Billing and usage

| Term | Meaning in this ticket |
|---|---|
| Independent usage evidence | A record of what the application did, collected separately from the billing system. It lets a later audit check the invoice against observed activity. |
| Source, producer, source operator | The **source** is the registered stream sending records (`app`). The **producer** identifies who supplied them (`demo-operator`). The **source operator** submits deliveries and attests the period on the producer’s behalf. |
| Usage event, row, event ID | One record of activity. Its `event_id` identifies it within its workspace and source. If the source sends `e5` twice with the same details, it still contributes one unique row. |
| Execution, attempt, outcome | One try at doing the work, identified by `attempt_id`. The outcome records whether it succeeded, failed or was cancelled. A failed attempt is still evidence of activity. |
| Task, logical operation ID, retry | A task is the customer’s underlying unit of work. Attempts `a4` and `a5` both belong to `task_3`. The shared `logical_operation_id` lets a later audit recognise that the work was tried again. |
| Meter, unit, quantity, mapping | A meter names what is measured, a unit says how it is counted, and quantity gives the count on a row. The example registration maps the `tasks` meter to the `task` unit. |
| Scope, workspace, account, mode, region | The scope says whose records a check covers. The example belongs to workspace `demo`, billing account `acct_demo`, test mode and the UK region. Mode distinguishes test data from live billing data. |
| Partition | A named subdivision of a source stream. The manifest entry `{"main": 5}` means the producer expects five unique events in the partition called `main`. |
| Period, interval, boundary | The time covered by a close. `start` is included and `end_exclusive` is the first instant outside the period. An event exactly at midnight UTC on 1 December belongs to the next period. UTC is the time standard indicated by `Z` in the fixture. |
| Manifest, attestation, control total | The **manifest** is the submitted record. The **attestation** is the producer’s statement that the interval is complete. A **control total** is an independently supplied number the auditor can check, such as the five expected events in `main`. |
| Closed-through timestamp | `closed_through_exclusive` is the cutoff up to which the producer attests completeness. For the November close it must reach at least the start of December. |
| Period close, completeness, attested zero | A close checks the received rows against the manifest. A complete period can have zero events when the producer attests zero and the checks pass. A missing manifest leaves the total unverified. |
| Snapshot, snapshot ID, pinned rows | A snapshot fixes the evidence for one successful close. Its `snapshot_id` lets a later caller retrieve those same rows even if new evidence changes the current period’s status. |
| Invoice, pricing, billable task, cost | An invoice records what the customer was charged. Pricing rules determine which tasks qualify for a charge and at what rate. Cost is what the provider charged the business to execute the work. T01 supplies the evidence for those later calculations. |
| Invoice comparison, retry attribution | Comparison checks the charge expected under the pricing rule against the invoice. Retry attribution explains a difference when billing records identify which attempts were charged. A repeated attempt alone establishes only that the work ran again. |

### API and worker

| Term | Meaning in this ticket |
|---|---|
| API, endpoint, HTTP | The application programming interface (API) is how another program talks to the auditor. An endpoint is one operation at an address, such as `POST /v1/usage/batches`. HTTP is the protocol used to send the request and receive the response. |
| GET, POST, URL, query | GET reads information and POST submits it. A URL identifies the address. The query after `?` supplies parameters, such as the start and end of the requested period. |
| Request body, payload, JSON, header | The body carries the data being sent (the payload). JSON is the text format used for that data. Headers carry information alongside it, such as the source credential, submission key and content type `application/json`. |
| Batch, delivery, redelivery, replay | A batch groups one or more events into a submission. Redelivery sends a previously delivered event again. In the walkthrough, replay resends `e5`. In a downstream audit, replay means reading a pinned snapshot to reproduce a result. |
| Idempotency key, submission key | Two names for the request identifier in the `Idempotency-Key` header. Retrying the same request with the same key retrieves its original receipt for seven days. A fresh key creates a new submission, whose events are still checked for duplicates. |
| Receipt, job ID, queue, worker | A receipt acknowledges a submission and gives its `job_id`. The queue holds work awaiting validation. The worker takes a queued job, checks its contents and saves its result. |
| Polling, timeout, job state | Polling means reading the job repeatedly until it finishes. A timeout is the client’s limit on waiting. `succeeded` means the job completed its checks, `partial` flags a blocking issue such as a conflict or a failed control, and `failed` records a rejection or processing failure. |
| Accepted, identical, conflicting | Worker counts for a batch. **Accepted** counts new event IDs. **Identical** counts repeats matching the stored record. **Conflicting** counts deliveries that reuse an ID with different details. The original observation remains available for review. |
| HTTP 202, 409, 422 | **202** acknowledges queued work. **409** reports a conflict, such as a reused submission key with a changed body. **422** reports invalid input. Row validation identifies the field and the row index, counting the first row as zero. |
| Uvicorn, application factory, OpenAPI | Uvicorn is the server that takes HTTP requests for the Python app. The factory function builds the app when the server starts. OpenAPI describes the available HTTP operations, and the walkthrough reads `/openapi.json` to check readiness. |
| Pipeline, downstream caller, public interface | The pipeline is the sequence from submission through validation to close. A downstream caller uses the result later. The public interface is the set of operations it can rely on, such as `Evidence.period(...)` and `snapshot_events(...)`. |

### Database and access

| Term | Meaning in this ticket |
|---|---|
| PostgreSQL, SQLite, Psycopg, libpq | PostgreSQL stores the service’s records and jobs. SQLite is the file-based database used in offline tests. Psycopg is the Python library that connects the service to PostgreSQL, and `libpq` is the PostgreSQL client library it uses here. |
| Cluster, instance, data directory | A PostgreSQL cluster is a collection of databases managed together. The instance is the running server. Its data directory, stored in `$pgData` in the demo, holds the cluster’s files. |
| Schema, migration, transaction, rollback | A schema defines the structure of data, such as required event fields or database tables. A migration creates or updates the database structure. A transaction groups database changes so they take effect together. Rolling it back discards the uncommitted changes. |
| Host, port, bind, loopback | The host identifies a machine and the port selects a service on it. To bind is to listen at that address. The loopback address `127.0.0.1` connects to the same machine running the command. |
| Credential, authentication, bearer token | A credential is a password or token presented as proof of identity. Authentication checks it. The API’s `Authorization: Bearer …` header carries a token tied to a registered source. PostgreSQL uses a separate login and password. |
| Source registration, tenant, isolation, row-level security | Registration binds the source to its workspace and allowed partitions and meters. A tenant is a workspace whose data must stay separate. PostgreSQL’s row-level security enforces rules on which rows a login can access in its current scope, even when two tenants use the same external ID. |
| Role, privilege, administrator, runtime | A role is a database identity and a privilege is permission to perform an action. The administrator runs setup and migrations. The runtime role, `auditor_runtime`, has the permissions the running API and worker need. |
| Connection settings, password file | Database clients need a host, port, database name and login. Here `PGHOST` and `PGPORT` select the server, while `AUDITOR_DATABASE_URL` or `AUDITOR_MIGRATION_URL` selects a database and role. The password can come from a local PostgreSQL password file or `PGPASSWORD`. |
| SCRAM-SHA-256, UTF-8, C locale | The `initdb` settings select a password authentication method, a text encoding for characters and the cluster’s default sorting and character-classification conventions, respectively. |
| PostgreSQL command-line tools | `initdb` creates a cluster, `postgres` runs the server, `pg_isready` checks whether it accepts connections, `createdb` creates a database, `createuser` creates a role and `pg_ctl` controls the server. |

### Commands and testing

| Term | Meaning in this ticket |
|---|---|
| PowerShell, shell, session, environment variable | PowerShell is the command interpreter (shell). A session is one running shell. Values written as `$env:NAME` are settings that processes started from that shell inherit. |
| Process, background, executable, exit code | An executable file starts a program. A running copy is a process. A background process lets you keep typing in the shell. The exit code reports how a command ended, conventionally zero for success. |
| Repository root, working directory, path, `PATH` | The root is the project’s top folder. The working directory is the folder relative paths start from, written as `.`. A path locates a file or folder. The `PATH` environment variable lists folders the shell searches for executables, often named `bin`. |
| CPython, interpreter, virtual environment | CPython is the Python implementation used here. Its interpreter executes Python code. A virtual environment (`.venv`) gives the project its own interpreter entry point and installed packages. |
| Package, dependency, pip, package index, lock file | A package is installable software. A dependency is software another package needs. Pip installs packages from an index or local files. The lock file `requirements.lock` pins the versions for this service. |
| Wheel, wheelhouse, OS, architecture | A wheel is a prebuilt Python package, and a wheelhouse is a folder of wheels. Compatibility can depend on the Python version, operating system (OS) and processor architecture, such as x86-64. |
| Module, import, function, class, method, dotted name | A module groups Python code, often in one file. Importing it makes its definitions available. A function is a callable operation. A class groups related data and operations, and a method is an operation defined on a class. A dotted name identifies a target by its Python path. |
| Argument, flag, pipe, standard input | Arguments supply values to a command and flags select options such as `-v` for verbose test output. A pipe passes one command’s output to the next. Standard input is the stream Python reads when invoked as `& $py -`. |
| GUID, fixture, defaults | A GUID is a generated identifier used here to give each demo run its own submission keys. A fixture is a repeatable sample input. Its `event_defaults` supply fields shared by all five rows before individual event fields are applied. |
| Test runner, suite, discovery, unit test | The runner (`unittest`) executes tests. A suite is a group of tests. Discovery finds them by searching directories and matching filenames. A unit test checks one component, such as a validation rule. |
| Boundary test, pipeline test, in-process, native test | A boundary test checks that modules use their public interfaces. A pipeline test exercises multiple steps together. In-process checks call the app within the test program. The native suite starts real PostgreSQL processes and also checks an HTTP server and a separate worker. |
| Close policy, A/B comparison | A close policy decides whether the evidence satisfies the controls. The A/B test gives two policies the same fixture in separate databases so that a different result can be traced to the policy. |
| Ticket, acceptance criterion, scenario, coverage | T01 is the unit of work. A criterion is a condition it must meet. A scenario such as A06 describes inputs and expected results. The coverage table identifies the part of each scenario verified by T01. |
| Docker, image, GitHub Actions, release | Docker packages a service and its runtime into an image that can be run as a container. GitHub Actions runs automated workflows against project revisions. The later release workflow tests and publishes a particular image for deployment. |
