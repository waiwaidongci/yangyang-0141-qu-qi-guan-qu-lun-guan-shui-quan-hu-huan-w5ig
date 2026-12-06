CREATE TABLE flow_observations (
    sample_code text PRIMARY KEY,
    canal_code text NOT NULL REFERENCES canal_branches(code),
    observed_at timestamptz NOT NULL,
    opening_pct double precision NOT NULL CHECK (opening_pct > 0 AND opening_pct <= 100),
    head_cm double precision NOT NULL CHECK (head_cm > 0 AND head_cm <= 250),
    flow_lps double precision NOT NULL CHECK (flow_lps > 0 AND flow_lps <= 1000),
    ticket_ref text NOT NULL,
    UNIQUE (canal_code, observed_at)
);
CREATE INDEX flow_observation_cohort ON flow_observations(canal_code, observed_at, sample_code);
