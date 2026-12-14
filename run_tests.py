import unittest
import sys

if __name__ == '__main__':
    test_loader = unittest.TestLoader()
    test_suite = test_loader.discover('tests', pattern='test_*.py')
    test_runner = unittest.TextTestRunner()
    result = test_runner.run(test_suite)
    if (not result.wasSuccessful()) :
        sys.exit(1) #tells GitHub Actions the tests failed (otherwise it always shows them as passing)
