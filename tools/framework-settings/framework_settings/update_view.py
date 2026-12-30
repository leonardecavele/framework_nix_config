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
PROBLEMS = ("blocked", "failed", "stale")


def matches(query: str) -> bool:
    terms = "framework system updates nixos upgrade stable release nixpkgs maintenance"
    return all(word in terms for word in query.casefold().split())


def restriction(status, session, embedded: bool) -> str:
    """Explain a missing action without starting another check or reading the network."""
    if (
        status.state in ACTIVE
        or status.state == "pending"
        or status.state not in TITLES
    ):
        return ""
    if session.readonly:
        return "Read only. Open a writable checkout to prepare or install updates."
    if session.unverified:
        return "Check Previous operations before retrying the last deployment."
    if session.profile_target:
        return "The selected system changed. Reopen Config to review the next boot."
    if session.values != session.saved:
        return "Review your unsaved preferences first."
    if not session.active or not session.profile_available:
        return "Cannot verify the running system or next boot. Open Config on the installed system."
    if session.active != session.saved:
        return "Saved preferences differ from the running system. Review them in Overview first."
    if status.ready and embedded:
        return "Open standalone Framework Config to install this update."
    return ""


def primary(status, session, embedded: bool) -> str:
    if (
        status.state not in TITLES
        or status.state in ACTIVE
        or status.state == "pending"
        or restriction(status, session, embedded)
    ):
        return ""
    return "review" if status.ready else "prepare"
