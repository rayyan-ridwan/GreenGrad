import re

with open('greengrad/policy.py', 'r') as f:
    content = f.read()

# add reset() to BasePolicy
base_policy_repl = """class BasePolicy(ABC):
    \"\"\"Base class for threshold-based policies.\"\"\"

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        pass
        
    def reset(self) -> None:
        pass"""
content = content.replace("""class BasePolicy(ABC):
    \"\"\"Base class for threshold-based policies.\"\"\"

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        pass""", base_policy_repl)

composite_repl = """    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        all_violations: list[Violation] = []
        all_passed = True
        
        results = [policy.check(snapshot) for policy in self.policies]

        if self.require_all:
            # AND: all must pass
            for result in results:
                all_violations.extend(result.violations)
                if not result.passed:
                    all_passed = False
            passed = all_passed
        else:
            # OR: at least one must pass
            passed = any(r.passed for r in results)
            if not passed:
                # Only include violations if it failed overall
                for result in results:
                    all_violations.extend(result.violations)

        return PolicyResult(passed=passed, violations=all_violations)

    def reset(self) -> None:
        for policy in self.policies:
            policy.reset()"""

content = re.sub(r'    def check\(self, snapshot: ResourceSnapshot\) -> PolicyResult:.*?(?=\n\n@dataclass\(slots=True\)\nclass EnergyBudgetPolicy:)', composite_repl, content, flags=re.DOTALL)

rolling_repl = """    def __post_init__(self):
        self._history = []
        
    def reset(self) -> None:
        self._history.clear()"""

content = content.replace("""    def __post_init__(self):
        self._history = []""", rolling_repl)

with open('greengrad/policy.py', 'w') as f:
    f.write(content)

with open('greengrad/trainer.py', 'r') as f:
    content = f.read()

trainer_run_repl = """    def run(
        self,
        steps: int,
        step_fn: Callable[[int, ResourceSnapshot], Any],
        on_violation: Callable[[int, ResourceSnapshot, PolicyResult], None] | None = None,
    ) -> TrainingResult:
        if steps <= 0:
            raise ValueError("steps must be greater than zero")

        if self._policy is not None and hasattr(self._policy, "reset"):
            self._policy.reset()

        outputs: list[Any] = []"""

content = re.sub(r'    def run\(.*?\) -> TrainingResult:\n        if steps <= 0:\n            raise ValueError\("steps must be greater than zero"\)\n\n        outputs: list\[Any\] = \[\]', trainer_run_repl, content, flags=re.DOTALL)

with open('greengrad/trainer.py', 'w') as f:
    f.write(content)
