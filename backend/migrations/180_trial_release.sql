CREATE TABLE trial_release_orders (
    canal_code text NOT NULL REFERENCES canal_branches(code),
    trial_date date NOT NULL,
    opening_pct double precision NOT NULL CHECK (opening_pct > 0 AND opening_pct <= 100),
    job_id uuid NOT NULL UNIQUE REFERENCES worker_jobs(id),
    filed_by bigint REFERENCES app_users(id),
    filed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (canal_code, trial_date)
);
