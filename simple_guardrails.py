from typing import Any, Dict, List, Optional, Union

class ValidationResult:
    def __init__(self, outcome: str, fix_value: Optional[str] = None, error_message: Optional[str] = None):
        self.outcome = outcome
        self.fix_value = fix_value
        self.error_message = error_message
        
    @property
    def validation_passed(self):
        return self.outcome == "pass"

class PassResult(ValidationResult):
    def __init__(self):
        super().__init__("pass")

class FailResult(ValidationResult):
    def __init__(self, error_message: str, fix_value: str):
        super().__init__("fail", fix_value, error_message)

def register_validator(name: str, data_type: str):
    def decorator(cls):
        return cls
    return decorator

class Validator:
    def __init__(self, on_fail: str = "noop", **kwargs):
        self.on_fail = on_fail

    def validate(self, value: Any, metadata: Dict = {}) -> ValidationResult:
        return PassResult()

class ValidationOutcome:
    def __init__(self, raw_llm_output: str, validated_output: Optional[str], validation_passed: bool, error: Optional[str] = None):
        self.raw_llm_output = raw_llm_output
        self.validated_output = validated_output
        self.validation_passed = validation_passed
        self.error = error

class Guard:
    def __init__(self):
        self.validators = []

    def use_many(self, *validators):
        self.validators.extend(validators)
        return self

    def validate(self, llm_output: str) -> ValidationOutcome:
        current_value = llm_output
        hard_blocked = False
        error_msg = None

        for validator in self.validators:
            result = validator.validate(current_value)
            if isinstance(result, FailResult):
                if result.fix_value and "BLOCKED" in result.fix_value:
                    # Critical block — caller must retry with LLM
                    return ValidationOutcome(
                        raw_llm_output=llm_output,
                        validated_output=result.fix_value,
                        validation_passed=False,
                        error=result.error_message
                    )
                elif result.fix_value:
                    # Masking fix applied — update the value and keep going.
                    # This is a valid, usable output; no LLM retry needed.
                    current_value = result.fix_value
                else:
                    # Fail with no fix strategy
                    hard_blocked = True
                    error_msg = result.error_message

        return ValidationOutcome(
            raw_llm_output=llm_output,
            validated_output=current_value,
            validation_passed=not hard_blocked,
            error=error_msg,
        )
