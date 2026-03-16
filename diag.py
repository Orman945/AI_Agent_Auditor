import sys
import os

print("Python Executable:", sys.executable)
print("Python Version:", sys.version)
print("System Path:", sys.path)

try:
    import guardrails
    print("Guardrails imported successfully!")
    print("File:", guardrails.__file__)
except ImportError as e:
    print("ImportError:", e)
except Exception as e:
    print("Other Exception:", e)
