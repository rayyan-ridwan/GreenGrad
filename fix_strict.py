import re

with open('greengrad/policy.py', 'r') as f:
    content = f.read()

# Make Violation and PolicyResult strict
violation_repl = """    @classmethod
    def from_dict(cls, data: dict) -> "Violation":
        try:
            sev = Severity(data["severity"])
        except ValueError:
            sev = Severity.CRITICAL
        return cls(
            policy_name=data["policy_name"],
            metric_name=data["metric_name"],
            threshold=data["threshold"],
            actual_value=data["actual_value"],
            severity=sev,
            message=data["message"],
        )"""
content = re.sub(r'    @classmethod\n    def from_dict\(cls, data: dict\) -> "Violation":.*?        \)', violation_repl, content, flags=re.DOTALL)


policy_result_repl = """    @classmethod
    def from_dict(cls, data: dict) -> "PolicyResult":
        return cls(
            passed=data["passed"],
            violations=[Violation.from_dict(v) for v in data.get("violations", [])]
        )"""
content = re.sub(r'    @classmethod\n    def from_dict\(cls, data: dict\) -> "PolicyResult":.*?        \)', policy_result_repl, content, flags=re.DOTALL)

with open('greengrad/policy.py', 'w') as f:
    f.write(content)


with open('greengrad/trainer.py', 'r') as f:
    content = f.read()

trainer_repl = """    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TrainingResult":
        from .policy import PolicyResult
        
        # enforce required fields
        if "steps" not in data or "outputs" not in data or "snapshots" not in data:
            raise ValueError("Missing required fields in TrainingResult")
            
        return cls(
            steps=data["steps"],
            outputs=data["outputs"],
            snapshots=[ResourceSnapshot.from_dict(s) for s in data["snapshots"]],
            policy_results=[PolicyResult.from_dict(p) for p in data.get("policy_results", [])],
            violations=data.get("violations", [])
        )"""

content = re.sub(r'    @classmethod\n    def from_dict\(cls, data: dict\[str, Any\]\) -> "TrainingResult":.*?        \)', trainer_repl, content, flags=re.DOTALL)

with open('greengrad/trainer.py', 'w') as f:
    f.write(content)
