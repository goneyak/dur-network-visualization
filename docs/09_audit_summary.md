# Engineering history and verification

The engineering work improved structural correctness, evidence traceability and reproducibility of the original network explorer.

| PR | Scope | Verified result |
| --- | --- | --- |
| [1](https://github.com/goneyak/dur-network-visualization/pull/1) | Source validation | Nine exact-snapshot quarantines; 1,741 accepted AC records |
| [2](https://github.com/goneyak/dur-network-visualization/pull/2) | Graph identity | One node per code; unordered edge keys; degree and conservation invariants |
| [3](https://github.com/goneyak/dur-network-visualization/pull/3) | Evidence semantics | Physical record provenance; no interpretive LLM summary |
| [4](https://github.com/goneyak/dur-network-visualization/pull/4) | Modular architecture | Streamlit-independent pipeline and presentation |
| [5](https://github.com/goneyak/dur-network-visualization/pull/5) | Research revalidation | Six analyses rebuilt; historical topology compared by codes |
| [6](https://github.com/goneyak/dur-network-visualization/pull/6) | Search and comparison | Four-tab app, source-level lookup and exports |
| [7](https://github.com/goneyak/dur-network-visualization/pull/7) | Reproducibility | Pinned reference environment, independent identical analysis outputs |
| Final audit | Documentation and retired code | Results, legacy artifact guards and automated checks |

## Verification boundaries and future work

- Nine malformed rules require authoritative source confirmation.
- IC is structurally audited, but not integrated with AC graph semantics.
- Live hosting revision, source publisher attribution and redistribution terms are unverified. No license is inferred from public visibility.
- Historical screenshots are labelled; current screenshots and rendering benchmarks remain optional.
- Linux reference constraints are not a universal lock. CI does not certify clinical applicability or production deployment.

## Historical artifacts

The original project is recoverable from the [pre-audit revision](https://github.com/goneyak/dur-network-visualization/tree/4aca479ab9100fff457da93b4ba472b34f2121f0). Original notebooks and one-off analysis mutators are preserved in Git history; the current versions are non-executable retirement notices or retired entry points. The active analysis is `src.revalidate_findings`. Historical processed tables remain for topology comparison only.
