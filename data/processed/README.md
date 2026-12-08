# Historical processed data — comparison only

These CSV files predate the strict source audit. They are retained unchanged solely to compare historical and regenerated graph topology. Do not treat them as current validated output. The application does not load them.

Regenerate current results in a separate directory from the repository root:

```bash
python -m src.revalidate_findings --output-dir analysis_output
```

See [revalidated results](../../docs/08_revalidated_results.md). Do not overwrite the historical tables.
