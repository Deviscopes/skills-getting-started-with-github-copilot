# Contributing

## Quickstart

1. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install the project dependencies and pytest:

   ```bash
   pip install -r requirements.txt pytest
   ```

3. Run the test suite from the repository root:

   ```bash
   pytest
   ```

`pytest.ini` sets `pythonpath = .`, so pytest can import the application modules directly from the repository root.
