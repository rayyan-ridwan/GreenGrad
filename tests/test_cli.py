import os
import json
import subprocess

def test_cli_run_to_json_to_report(tmp_path):
    json_path = tmp_path / "result.json"
    
    # Run -> JSON
    cmd_run = ["greengrad", "run", "--steps", "5", "--max-power", "250", "--output", "json", "--no-gpu"]
    res_run = subprocess.run(cmd_run, capture_output=True, text=True)
    assert res_run.returncode == 0
    
    data = json.loads(res_run.stdout)
    assert data["steps"] == 5
    assert "snapshots" in data
    assert len(data["snapshots"]) == 5
    
    with open(json_path, "w") as f:
        f.write(res_run.stdout)
        
    # JSON -> Report
    cmd_report = ["greengrad", "report", str(json_path)]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    res_report = subprocess.run(cmd_report, capture_output=True, text=True, env=env)
    assert res_report.returncode == 0
    
    report_output = res_report.stdout
    assert "GreenGrad Training Report" in report_output
    assert "Steps recorded: **5**" in report_output

def test_cli_report_malformed(tmp_path):
    json_path = tmp_path / "bad_result.json"
    with open(json_path, "w") as f:
        f.write('{"steps": 5, "missing_outputs": []}')
        
    cmd_report = ["greengrad", "report", str(json_path)]
    res_report = subprocess.run(cmd_report, capture_output=True, text=True)
    assert res_report.returncode == 1
    assert "Error parsing data" in res_report.stderr
