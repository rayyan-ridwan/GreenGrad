import re

# Add to_dict and from_dict to Violation and PolicyResult
with open('greengrad/policy.py', 'r') as f:
    content = f.read()

violation_repl = """@dataclass(slots=True)
class Violation:
    \"\"\"Represents a policy violation.\"\"\"

    policy_name: str
    metric_name: str
    threshold: float
    actual_value: float
    severity: Severity
    message: str

    def to_dict(self) -> dict:
        return {
            "policy_name": self.policy_name,
            "metric_name": self.metric_name,
            "threshold": self.threshold,
            "actual_value": self.actual_value,
            "severity": self.severity.value,
            "message": self.message,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Violation":
        try:
            sev = Severity(data["severity"])
        except ValueError:
            sev = Severity.CRITICAL
        return cls(
            policy_name=data.get("policy_name", "unknown"),
            metric_name=data.get("metric_name", "unknown"),
            threshold=data.get("threshold", 0.0),
            actual_value=data.get("actual_value", 0.0),
            severity=sev,
            message=data.get("message", ""),
        )
"""

policy_result_repl = """@dataclass(slots=True)
class PolicyResult:
    \"\"\"Result of a policy check.\"\"\"

    passed: bool
    violations: list[Violation]

    @property
    def has_critical(self) -> bool:
        return any(v.severity == Severity.CRITICAL for v in self.violations)

    @property
    def has_warnings(self) -> bool:
        return any(v.severity == Severity.WARNING for v in self.violations)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "violations": [v.to_dict() for v in self.violations],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PolicyResult":
        return cls(
            passed=data.get("passed", True),
            violations=[Violation.from_dict(v) for v in data.get("violations", [])]
        )
"""

content = re.sub(r'@dataclass\(slots=True\)\nclass Violation:.*?    message: str\n', violation_repl, content, flags=re.DOTALL)
content = re.sub(r'@dataclass\(slots=True\)\nclass PolicyResult:.*?    def has_warnings\(self\) -> bool:\n        return any\(v.severity == Severity\.WARNING for v in self\.violations\)\n', policy_result_repl, content, flags=re.DOTALL)

with open('greengrad/policy.py', 'w') as f:
    f.write(content)


with open('greengrad/trainer.py', 'r') as f:
    content = f.read()

trainer_repl = """    def to_dict(self) -> dict[str, Any]:
        return {
            "steps": self.steps,
            "outputs": self.outputs,
            "snapshots": [s.to_dict() for s in self.snapshots],
            "policy_results": [p.to_dict() for p in self.policy_results],
            "violations": self.violations,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TrainingResult":
        from .policy import PolicyResult
        return cls(
            steps=data.get("steps", 0),
            outputs=data.get("outputs", []),
            snapshots=[ResourceSnapshot.from_dict(s) for s in data.get("snapshots", [])],
            policy_results=[PolicyResult.from_dict(p) for p in data.get("policy_results", [])],
            violations=data.get("violations", [])
        )
"""

content = re.sub(r'    def to_dict\(self\) -> dict\[str, Any\]:.*?(?=\n\nclass SustainableTrainer:)', trainer_repl, content, flags=re.DOTALL)

with open('greengrad/trainer.py', 'w') as f:
    f.write(content)

with open('greengrad/cli.py', 'r') as f:
    content = f.read()

cli_repl = """    try:
        # Reconstruct result
        from .trainer import TrainingResult
        result = TrainingResult.from_dict(data)
        snapshots = result.snapshots
        policy_results = result.policy_results
    except (KeyError, ValueError, TypeError, AttributeError) as e:"""

content = re.sub(r'    try:\n        # Reconstruct result.*?    except \(KeyError, ValueError, TypeError, AttributeError\) as e:', cli_repl, content, flags=re.DOTALL)

with open('greengrad/cli.py', 'w') as f:
    f.write(content)
