# Data dictionary

The application uses the original Korean CSV field names and a separate derived graph schema. Source fields are retained in the evidence index even when they are not used to construct the graph.

## Source fields

| Field | Meaning | Implemented use |
| --- | --- | --- |
| `DUR일련번호` | Rule identifier | Source evidence |
| `DUR유형` | DUR type | Source evidence |
| `DUR성분코드` | Primary ingredient code | Node identity, overlay join, evidence lookup |
| `DUR성분명영문`, `DUR성분명` | English and Korean names | AC endpoint labels and aliases, evidence |
| `단일복합구분코드`, `복합제`, `관계성분` | Combination and related-ingredient descriptors | Preserved source context |
| `병용금기DUR성분코드` | Paired AC code | Second endpoint and pair lookup |
| `병용금기DUR성분영문명`, `병용금기DUR성분명` | Paired names | Endpoint labels and aliases |
| `병용금기단일복합구분코드`, `병용금기복합제`, `병용금기관계성분` | Paired ingredient descriptors | Preserved source context |
| `약효분류코드`, `병용금기약효분류` | Efficacy classification | Source context where present |
| `금기내용` | Rule text | AC reason aggregation, overlay summaries, literal source search |
| `연령기준` | Age criterion | BC summary |
| `등급` | Rule grade | CC summary |
| `1일최대용량` | Maximum daily dose | DC rule-field candidate |
| `최대투여기간` | Maximum duration | EC rule-field candidate |
| `효능군`, `계열명` | Efficacy group and class | GC summary; class used for GC/AC overlap |
| `고시일자`, `제형`, `상태`, `비고` | Notice date, formulation, status, remarks | Preserved evidence context; not patient-specific filtering |

DC and EC select the first available rule and reason column from explicit candidate lists in [pipeline.py](../src/pipeline.py). Missing summaries use a placeholder rather than inferred clinical values.

## Derived graph tables

| Structure | Fields and semantics |
| --- | --- |
| Edge | `source_code`, `target_code` (sorted unordered key); bilingual endpoint labels and aliases; `raw_count`; aggregated reason fields and literal preview |
| Node | `code`, `label_eng`, `label_kor`, `aliases`, `degree` |
| BC | `is_age_contra`, `age_rule`, `age_reason` |
| CC | `is_preg_contra`, `preg_grade`, `preg_reason` |
| FC | `is_elderly_caution`, `elderly_reason` |
| GC | `is_group_overlap`, `group_name`, `class_name` |
| DC | `is_dose_caution`, `dose_rule`, `dose_reason` |
| EC | `is_duration_caution`, `duration_rule`, `duration_reason` |

The graph uses unique code keys, not names. Edge counts preserve accepted AC source-row multiplicity. Missing overlay flags mean no accepted listing was found, not absence of contraindication.

## Evidence index

Each accepted record retains `category`, primary code, paired AC code where applicable, `_source_file`, `_source_line`, `_source_blob_sha` and `_source_fields_json`. Evidence display reconstructs the original named fields. AC pair lookup matches either original direction; ingredient lookup retrieves separate non-AC records.

See [graph identity](../src/graph_identity.py), [evidence lookup](../src/evidence.py) and [source loader](../src/dur_loader.py).
