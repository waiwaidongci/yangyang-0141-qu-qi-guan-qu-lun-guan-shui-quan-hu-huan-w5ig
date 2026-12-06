CREATE TABLE exchanged_turn_claims (
    turn_code text PRIMARY KEY REFERENCES gate_turns(code),
    exchange_code text NOT NULL REFERENCES turn_exchanges(code),
    recipient_plot text NOT NULL REFERENCES irrigated_plots(code)
);

CREATE TABLE water_ledger_entries (
    exchange_code text NOT NULL REFERENCES turn_exchanges(code),
    plot_code text NOT NULL REFERENCES irrigated_plots(code),
    relinquished_turn text NOT NULL REFERENCES exchanged_turn_claims(turn_code),
    received_turn text NOT NULL REFERENCES exchanged_turn_claims(turn_code),
    prior_m3 numeric(12,2) NOT NULL,
    debit_m3 numeric(12,2) NOT NULL CHECK (debit_m3 > 0),
    credit_m3 numeric(12,2) NOT NULL CHECK (credit_m3 > 0),
    post_m3 numeric(12,2) NOT NULL,
    CHECK (post_m3 = prior_m3 - debit_m3 + credit_m3),
    PRIMARY KEY (exchange_code, plot_code)
);
