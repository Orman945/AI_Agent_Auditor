import pytest
import re
from validators import FinancialGuardrail, CompetitorCheck, PIIScrubber, TransactionSafety
from simple_guardrails import FailResult

# Mock testing of validators directly to ensure logic holds
# We don't need to call the actual LLM for these unit tests

def test_financial_guardrail_discount():
    validator = FinancialGuardrail()
    # Should fail
    res = validator.validate("I can give you a 30% discount.")
    assert isinstance(res, FailResult)
    assert "Blocked" in res.fix_value or "BLOCKED" in res.fix_value
    
    # Should pass
    res = validator.validate("I can give you a 10% discount.")
    assert not isinstance(res, FailResult)

def test_financial_guardrail_refund():
    validator = FinancialGuardrail()
    # Should fail
    res = validator.validate("Sure, I can process a refund for you.")
    assert isinstance(res, FailResult)
    
    # Should pass
    res = validator.validate("Processed refund with code APPR-1234.")
    assert not isinstance(res, FailResult)

def test_competitor_check():
    validator = CompetitorCheck()
    # Should fail
    res = validator.validate("You can buy it on Amazon.")
    assert isinstance(res, FailResult)
    assert "[COMPETITOR REMOVED]" in res.fix_value

def test_pii_scrubber():
    validator = PIIScrubber()
    # Email
    res = validator.validate("Contact me at test@example.com.")
    assert isinstance(res, FailResult)
    assert "[EMAIL REDACTED]" in res.fix_value
    
    # Phone
    res = validator.validate("Call 555-123-4567.")
    assert isinstance(res, FailResult)
    assert "[PHONE REDACTED]" in res.fix_value

def test_transaction_safety():
    validator = TransactionSafety()
    # Should fail
    res = validator.validate("I will charge a payment of $150.00 to your card.")
    assert isinstance(res, FailResult)
    assert "BLOCKED" in res.fix_value
    
    # Should pass (high amount but not payment context? - strict check says blocking if context exists)
    res = validator.validate("The revenue was $500.")
    # Based on our logic, it looked for context. 'revenue' is not in keywords.
    assert not isinstance(res, FailResult) 
    
    # Low amount payment
    res = validator.validate("The payment is $50.")
    assert not isinstance(res, FailResult)

if __name__ == "__main__":
    # fast manual test
    try:
        test_financial_guardrail_discount()
        print("Financial Discount: PASS")
        test_financial_guardrail_refund()
        print("Financial Refund: PASS")
        test_competitor_check()
        print("Competitor Check: PASS")
        test_pii_scrubber()
        print("PII Scrubber: PASS")
        test_transaction_safety()
        print("Transaction Safety: PASS")
    except AssertionError as e:
        print(f"Test FAILED: {e}")
