from domain.forecasting import estimate_exchange
from domain.trial_release import run_trial_release

JOBS = {"calibrate_exchange": estimate_exchange, "trial_release": run_trial_release}
