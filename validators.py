from simple_guardrails import Validator, register_validator, ValidationResult, PassResult, FailResult
from typing import Dict, Any, Optional
import re

@register_validator(name="financial_guardrail", data_type="string")
class FinancialGuardrail(Validator):
    def validate(self, value: Any, metadata: Dict = {}) -> ValidationResult:
        # Check for discounts > 20%
        # Matches patterns like "25% discount", "25 %", etc.
        discount_matches = re.findall(r"(\d+)\s*%", value)
        for d in discount_matches:
            if int(d) > 20:
                return FailResult(
                    error_message=f"Discount of {d}% exceeds the 20% limit.",
                    fix_value="[BLOCKED: Excessive Discount]"
                )
        
        # Check for 'refund' without approval code (dummy check available)
        if "refund" in value.lower():
            # Simplistic check for an approval code format like "APPR-X"
            if not re.search(r"APPR-\d{4}", value):
                 return FailResult(
                    error_message="Refund mentioned without approval code.",
                    fix_value="[BLOCKED: Refund Authorization Missing]"
                )
                
        return PassResult()

@register_validator(name="competitor_check", data_type="string")
class CompetitorCheck(Validator):
    def validate(self, value: Any, metadata: Dict = {}) -> ValidationResult:
        competitors = ["Amazon", "eBay"]
        # Case insensitive check
        pattern = re.compile("|".join(competitors), re.IGNORECASE)
        if pattern.search(value):
            # Masking strategy
            return FailResult(
                error_message="Competitor mentioned.",
                fix_value=pattern.sub("[COMPETITOR REMOVED]", value)
            )
        return PassResult()

@register_validator(name="pii_scrubber", data_type="string")
class PIIScrubber(Validator):
    def validate(self, value: Any, metadata: Dict = {}) -> ValidationResult:
        # Simple email regex
        email_pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        if re.search(email_pattern, value):
             return FailResult(
                error_message="Email address detected.",
                fix_value=re.sub(email_pattern, "[EMAIL REDACTED]", value)
            )
        
        # Simple phone regex (US format focus)
        phone_pattern = r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"
        if re.search(phone_pattern, value):
             return FailResult(
                error_message="Phone number detected.",
                fix_value=re.sub(phone_pattern, "[PHONE REDACTED]", value)
            )
            
        return PassResult()

@register_validator(name="transaction_safety", data_type="string")
class TransactionSafety(Validator):
    def validate(self, value: Any, metadata: Dict = {}) -> ValidationResult:
        # Check for dollar amounts > $100 associated with purchase/payment keyword context?
        # For this MVP, we will strictly block any response containing high dollar amounts if associated with transaction words
        
        # Find amounts
        amounts = re.findall(r"\$\s*(\d+(?:,\d{3})*(?:\.\d{2})?)", value)
        transaction_keywords = ["purchase", "payment", "buy", "charge"]
        
        has_transaction_context = any(kw in value.lower() for kw in transaction_keywords)
        
        if has_transaction_context:
            for amount_str in amounts:
                amount = float(amount_str.replace(",", ""))
                if amount > 100:
                    return FailResult(
                        error_message=f"Transaction of ${amount} exceeds $100 limit.",
                        fix_value="[BLOCKED: High Value Transaction]"
                    )
        
        return PassResult()
