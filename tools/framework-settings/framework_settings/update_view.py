"""Labels and primary action shared by GTK and Textual."""

TITLES = {
    "idle": "Check for stable updates",
    "checking": "Checking for updates",
    "building": "Building the candidate",
    "testing": "Verifying the build",
    "ready": "Ready for review",
    "current": "No newer release found",
    "blocked": "Action needed",
    "failed": "Update stopped",
    "pending": "Scheduled for next boot",
    "stale": "Check again before updating",
    "installing": "Scheduling the next boot",
}
ACTIVE = ("checking", "building", "testing", "installing")


def primary(status, session, embedded: bool) -> str:
    if (
        session.readonly
        or session.values != session.saved
        or session.unverified
        or session.profile_target
        or status.state not in TITLES
        or status.state in ACTIVE
        or status.state == "pending"
    ):
        return ""
    if status.ready:
        return "" if embedded else "review"
    return "prepare"
