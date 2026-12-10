# Historical processed tables

These CSVs are the original processed artifacts (386 unique node codes and 844 unique edge keys), retained unchanged for topology comparison. The application rebuilds its graph from the source snapshot and does not load these tables.

Regenerate current analysis outputs separately from the repository root:

```bash
python -m src.revalidate_findings --output-dir analysis_output
```

See [research results](../../docs/08_revalidated_results.md) for the comparison and current metrics. Preserve the original tables rather than overwriting them.
