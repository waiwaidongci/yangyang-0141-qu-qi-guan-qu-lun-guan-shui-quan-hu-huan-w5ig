CREATE TABLE canal_branches (
    code text PRIMARY KEY,
    label text UNIQUE NOT NULL
);

CREATE TABLE irrigated_plots (
    code text PRIMARY KEY,
    canal_code text NOT NULL REFERENCES canal_branches(code),
    holder text NOT NULL,
    allocation_m3 numeric(12,2) NOT NULL,
    minimum_m3 numeric(12,2) NOT NULL CHECK (minimum_m3 >= 0),
    balance_m3 numeric(12,2) NOT NULL,
    UNIQUE (code, canal_code),
    CHECK (allocation_m3 >= minimum_m3 AND balance_m3 >= minimum_m3)
);

CREATE TABLE gate_turns (
    code text PRIMARY KEY,
    canal_code text NOT NULL REFERENCES canal_branches(code),
    plot_code text NOT NULL,
    starts_at timestamptz NOT NULL,
    ends_at timestamptz NOT NULL,
    opening_pct double precision NOT NULL CHECK (opening_pct > 0 AND opening_pct <= 100),
    head_cm double precision NOT NULL CHECK (head_cm > 0 AND head_cm <= 250),
    FOREIGN KEY (plot_code, canal_code) REFERENCES irrigated_plots(code, canal_code),
    CHECK (ends_at > starts_at AND ends_at <= starts_at + interval '12 hours')
);
CREATE INDEX gate_turn_schedule ON gate_turns(canal_code, starts_at, ends_at);
