# PlaywrightAuthor + pytest Integration

This example shows how to integrate PlaywrightAuthor with pytest for browser automation testing.

## Features

- **Pytest Fixtures**: Reusable browser setup with proper teardown
- **Profile Management**: Testing with different user profiles
- **Error Handling**: Error handling and recovery
- **Parallel Testing**: Concurrent test execution with different profiles
- **Authentication Testing**: Login flows and authenticated scenarios
- **Performance Testing**: Basic performance assertions

## Installation

```bash
pip install playwrightauthor pytest pytest-asyncio pytest-xdist
```

## Running Tests

```bash
# Run all tests
pytest

# Run tests with verbose output
pytest -v

# Run tests in parallel (requires pytest-xdist)
pytest -n 4

# Run specific test categories
pytest -m "smoke"
pytest -m "auth"
pytest -m "performance"
```

## Test Structure

- `conftest.py` - Pytest fixtures and configuration
- `test_basic.py` - Basic browser automation tests
- `test_authentication.py` - Login and authentication testing
- `test_profiles.py` - Multi-profile testing scenarios
- `test_performance.py` - Performance and reliability tests
- `test_async.py` - Async browser testing patterns

## Best Practices

1. **Use Fixtures**: Use pytest fixtures for browser setup
1. **Profile Isolation**: Use different profiles for different test categories
1. **Error Recovery**: Implement error handling and cleanup
1. **Timeouts**: Set appropriate timeouts for network operations
1. **Parallel Safe**: Ensure tests can run in parallel without conflicts

## Explicit live-browser opt-in

The root test run uses the offline tests directory. To run these live-browser
examples explicitly, use `pytest examples/pytest --run-browser-examples`.
Without that flag the examples skip before browser fixtures run.
