# CSV Quality Checker

Checks any CSV file against rules written in JSON and produces an HTML report. Python standard library only. Sample data is synthetic.

## Rules
`required`, `unique`, `number` (with `min` and `max`), `date`, `allowed` and `pattern`.

## Run it
    python checker.py sample_orders.csv rules.json
    python -m unittest -v

Open `report.html` to see the results. The sample file has 7 deliberate failures.
The command exits with code 1 when a check fails, so a scheduler is able to stop the next step.
