## Debugging Finding: Overlapping BDD Step Definitions

### Problem

After adding tests for leading and trailing whitespace, pytest reported:

**16 passed, 3 failed**

The three failures involved whitespace-only identifiers for `region`, `cluster`, and `service`.

### Root Cause

Two pytest-bdd `@given` definitions could match the same Gherkin step.

The first expected:

```text
an ECS target whose {field} identifier contains only whitespace
```

The second expected:

```text
an ECS target whose {field} identifier contains {position} whitespace
```

The second parser could interpret the word `only` as the value of `{position}`.

However, the corresponding Python fixture only handled `leading` and `trailing`.

Consequently, the fixture returned valid configuration data instead of introducing whitespace-only values.

Pydantic correctly accepted the valid data, causing the negative tests to fail.

### Resolution

We changed the surrounding-whitespace step to:

```text
an ECS target whose {field} identifier has {position} whitespace
```

We updated both the Gherkin feature file and its corresponding Python step definition.

This eliminated the overlapping step definitions.

### Final Result

**19 tests passed.**

### Lessons Learned

1. A failing automated test does not necessarily indicate an application defect.
2. Parameterized Gherkin steps can unintentionally match other steps.
3. Test fixtures should be inspected when unexpected validation results occur.
4. BDD step definitions should use unambiguous wording.
5. Unexpected parameter values should produce explicit errors rather than silently returning valid test data.

## Future Improvement

Add an `else` branch to the surrounding-whitespace fixture to raise a `ValueError` when `position` is neither `leading` nor `trailing`.