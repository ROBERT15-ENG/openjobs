"""Feature flags for gradual rollout (v1 external apply vs v2 in-app apply)."""
import os

IN_APP_APPLY_DISABLED_MESSAGE = (
    "OpenJobs v1 does not accept in-app applications, cover letters, or resume uploads. "
    "Apply directly on the employer's website using the job listing link."
)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def enable_in_app_apply() -> bool:
    """When false (default), seekers apply only via external apply_url links."""
    return _env_bool("ENABLE_IN_APP_APPLY", False)