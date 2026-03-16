class MockDB:
    """
    A simple mock database to simulate checking against a backend system.
    In a real app, this would query SQL/Redis.
    """
    
    VALID_APPROVAL_CODES = {
        "APPR-1234",
        "APPR-5678",
        "APPR-9012",
        "APPR-3456"
    }

    @staticmethod
    def check_approval_code(code: str) -> bool:
        return code in MockDB.VALID_APPROVAL_CODES
