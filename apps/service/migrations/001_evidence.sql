CREATE TABLE evidence_job (
    workspace TEXT NOT NULL, stream TEXT NOT NULL, seq BIGINT NOT NULL,
    job_id TEXT NOT NULL, producer TEXT NOT NULL, kind TEXT NOT NULL,
    received_at TEXT NOT NULL, request_key TEXT, expires_at BIGINT NOT NULL,
    fingerprint TEXT NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL,
    result TEXT NOT NULL, receipt_status INTEGER NOT NULL CHECK (receipt_status IN (202, 422)),
    PRIMARY KEY (workspace, stream, seq),
    UNIQUE (workspace, stream, job_id),
    UNIQUE (workspace, stream, kind, request_key),
    CHECK (state IN ('queued', 'succeeded', 'partial', 'failed'))
);
CREATE INDEX evidence_queue ON evidence_job(workspace, stream, seq) WHERE state = 'queued';

CREATE TABLE usage_event (
    workspace TEXT NOT NULL, stream TEXT NOT NULL, event_key TEXT NOT NULL,
    first_seq BIGINT NOT NULL, occurred TEXT COLLATE "C" NOT NULL, payload TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    PRIMARY KEY (workspace, stream, event_key),
    FOREIGN KEY (workspace, stream, first_seq) REFERENCES evidence_job(workspace, stream, seq)
);
CREATE INDEX usage_interval ON usage_event(workspace, stream, occurred, first_seq);

CREATE TABLE evidence_gap (
    workspace TEXT NOT NULL, stream TEXT NOT NULL, job_seq BIGINT NOT NULL,
    occurred TEXT COLLATE "C", reason TEXT NOT NULL,
    FOREIGN KEY (workspace, stream, job_seq) REFERENCES evidence_job(workspace, stream, seq)
);
CREATE INDEX gap_interval ON evidence_gap(workspace, stream, occurred);

CREATE TABLE usage_period (
    workspace TEXT NOT NULL, stream TEXT NOT NULL, start_at TEXT NOT NULL, end_at TEXT NOT NULL,
    manifest_seq BIGINT NOT NULL,
    PRIMARY KEY (workspace, stream, start_at, end_at),
    FOREIGN KEY (workspace, stream, manifest_seq) REFERENCES evidence_job(workspace, stream, seq)
);
