from pathlib import Path

log_path = Path("build-output.log")
lines = log_path.read_text(errors="replace").splitlines() if log_path.exists() else []
diagnostics = []
for index, line in enumerate(lines):
    if "error:" in line or "does not override or implement" in line:
        start = max(0, index - 1)
        end = min(len(lines), index + 4)
        diagnostics.append(" | ".join(part.strip() for part in lines[start:end]))
summary = "; ".join(diagnostics[-12:]) or "\n".join(lines[-12:])
summary = summary.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
print(f"::error title=Gradle build failed::{summary[:4000]}")
