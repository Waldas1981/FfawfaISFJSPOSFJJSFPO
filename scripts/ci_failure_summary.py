from pathlib import Path

log_path = Path("build-output.log")
lines = log_path.read_text(errors="replace").splitlines() if log_path.exists() else []
markers = (
    "What went wrong:",
    "Execution failed for task",
    "Could not resolve",
    "Could not find",
    "error:",
    "cannot find symbol",
    "Caused by:",
)
useful = [line.strip() for line in lines if any(marker in line for marker in markers)]
summary = "; ".join(useful[-10:]) or "\n".join(lines[-12:])
summary = summary.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
print(f"::error title=Gradle build failed::{summary[:4000]}")
