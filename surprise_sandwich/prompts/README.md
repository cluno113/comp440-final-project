# prompts/

The instructions Claude gets when it builds a sandwich. `generator.py` uses the version named in `PROMPT_VERSION`, and every logged result records that version.

| File | Rule |
|---|---|
| `surprise_v3.txt` | **Current.** The surprise sandwich: exactly 1 bread, 1 protein and 1 cheese, plus any number of condiments and produce |
| `old/surprise_v2.txt` | Exactly 1 bread, 1 protein, 1 cheese, 1 condiment, 1–2 produce |
| `old/surprise_v1.txt` | 1 bread, 0–2 proteins, 1 cheese, 1–2 condiments, 1–2 produce |

Old versions are kept so earlier logged results can be traced to the prompt that made them.
