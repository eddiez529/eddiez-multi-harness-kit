"""Run a local handoff check or print a Windows task definition without installing it."""
import argparse
from datetime import datetime
from pathlib import Path
import os
import subprocess
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from workbench import facility  # noqa: E402


def task_xml(scope, state, first_run):
    """A daily local-time trigger. A logged-in user runs it without elevation."""
    start = datetime.strptime(first_run, "%Y-%m-%dT%H:%M")
    facility.validate_state_path(scope, state, facility.read_json(scope))
    shell = Path(sys.executable)
    if os.name == "nt":
        shell = shell.with_name("pythonw.exe")
        facility.safe(shell)
    task = ET.Element("Task", version="1.3",
                      xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task")
    node = ET.SubElement
    trigger = node(node(task, "Triggers"), "CalendarTrigger")
    node(trigger, "StartBoundary").text = start.isoformat()
    node(trigger, "Enabled").text = "true"
    node(node(trigger, "ScheduleByDay"), "DaysInterval").text = "1"
    user = node(node(task, "Principals"), "Principal", id="Owner")
    node(user, "LogonType").text = "InteractiveToken"
    node(user, "RunLevel").text = "LeastPrivilege"
    settings = node(task, "Settings")
    node(settings, "MultipleInstancesPolicy").text = "IgnoreNew"
    node(settings, "DisallowStartIfOnBatteries").text = "false"
    node(settings, "StopIfGoingOnBatteries").text = "false"
    node(settings, "StartWhenAvailable").text = "true"
    node(settings, "RunOnlyIfNetworkAvailable").text = "false"
    node(settings, "WakeToRun").text = "false"
    action = node(node(task, "Actions", Context="Owner"), "Exec")
    node(action, "Command").text = str(shell)
    node(action, "Arguments").text = subprocess.list2cmdline([
        "-I", "-B", "-X", "utf8", str(Path(__file__).resolve()), "scan",
        "--scope", str(scope), "--state", str(state), "--brief"])
    node(action, "WorkingDirectory").text = str(ROOT)
    return ET.tostring(task, encoding="unicode")


def main(argv):
    if argv and argv[0] == "task-xml":
        args = argparse.ArgumentParser(description=__doc__)
        args.add_argument("--scope", type=Path, required=True)
        args.add_argument("--state", type=Path, required=True)
        args.add_argument("--first-run", required=True, help="YYYY-MM-DDTHH:MM, local time")
        values = args.parse_args(argv[1:])
        try:
            print(task_xml(values.scope, values.state, values.first_run))
        except facility.ERRORS:
            args.error("Cannot prepare task with these inputs")
        return 0
    return facility.main(argv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
