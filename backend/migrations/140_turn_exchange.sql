CREATE TABLE turn_exchanges (
    code text PRIMARY KEY,
    offered_turn text NOT NULL REFERENCES gate_turns(code),
    requested_turn text NOT NULL REFERENCES gate_turns(code),
    rationale text NOT NULL,
    phase text NOT NULL DEFAULT 'draft' CHECK (phase IN ('draft', 'signed', 'refused')),
    filed_by bigint REFERENCES app_users(id),
    filed_at timestamptz NOT NULL DEFAULT now(),
    forecast_job_id uuid REFERENCES worker_jobs(id),
    reviewed_by bigint REFERENCES app_users(id),
    reviewed_at timestamptz,
    review_ref text,
    CHECK (offered_turn <> requested_turn),
    CHECK ((phase = 'draft') = (reviewed_at IS NULL))
);

CREATE TABLE plot_consents (
    exchange_code text NOT NULL REFERENCES turn_exchanges(code),
    plot_code text NOT NULL REFERENCES irrigated_plots(code),
    decision text NOT NULL CHECK (decision IN ('accepted', 'declined')),
    ticket_ref text NOT NULL UNIQUE,
    recorded_by bigint NOT NULL REFERENCES app_users(id),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (exchange_code, plot_code)
);

CREATE TABLE exchange_forecasts (
    exchange_code text PRIMARY KEY REFERENCES turn_exchanges(code),
    job_id uuid NOT NULL UNIQUE REFERENCES worker_jobs(id),
    offered_m3 numeric(12,2) NOT NULL CHECK (offered_m3 > 0),
    requested_m3 numeric(12,2) NOT NULL CHECK (requested_m3 > 0),
    holdout_mae_lps double precision NOT NULL CHECK (holdout_mae_lps >= 0),
    holdout_reference_mae_lps double precision NOT NULL CHECK (holdout_reference_mae_lps >= 0),
    sample_count integer NOT NULL CHECK (sample_count >= 20),
    sample_sha256 text NOT NULL,
    recalculated_at timestamptz NOT NULL DEFAULT now()
);
