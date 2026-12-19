import sys
import unittest
from file_exchange_starter import main

if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main(module="test_selfcheck", verbosity=2)
    else:
        main()
