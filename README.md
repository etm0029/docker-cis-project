# CIS Docker Benchmark Change Analyzer

| Ethan Monson | 904289102 | etm0029@auburn.edu |

LLM: `google/gemma-3-1b-it` (Gemma 3 1B instruction-tuned).

## Setup (Python 3.11)
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
Accept the Gemma license at https://huggingface.co/google/gemma-3-1b-it and authenticate with `huggingface-cli login` if required. The model is downloaded on the first real run. Do not commit access tokens. Install Hadolint from https://github.com/hadolint/hadolint/releases if scanning a dataset.

## Run
Place the instructor PDFs locally (do not publish the benchmark PDFs to GitHub). Run any of the five assigned pairs using:
```sh
python main.py docker-cis-v0.pdf docker-cis-v1.pdf
python main.py docker-cis-v0.pdf docker-cis-v2.pdf
python main.py docker-cis-v1.pdf docker-cis-v2.pdf
python main.py docker-cis-v1.pdf docker-cis-v1.pdf
python main.py docker-cis-v2.pdf docker-cis-v2.pdf
```
Use `--out outputs/v0-v1` etc. to keep runs separate. If the dataset becomes available, append `dockerfiles.zip` as the third positional argument. Without it, the program intentionally stops after rule mapping, without creating a misleading empty scan CSV.

## Design
The extractor validates PDFs and extracts numbered recommendation titles from actual recommendation pages. It classifies titles into seven stable KDE categories using zero-shot, few-shot and step-by-step prompts in batches. Each prompt and raw model response is logged. The final category is selected by majority vote; the original CIS section is used if no majority is available. Requirements are original titles, not generated paraphrases. This intentionally compares requirement names, not changes in the full descriptions, audit procedures or remediation text. Identical PDF bytes reuse the same extraction. YAML keys are stable and names/requirements are compared as sets; renumbering alone is not a change.

Task 3 maps only build-file-related requirements with conservative, partial Hadolint equivalents. Hadolint has no rule allowlist; the implementation invokes Hadolint in JSON mode and filters findings to mapped IDs, or retains all findings when there are no differences or no mappings. It does not claim full CIS coverage. The dataset is read directly from ZIP members without extraction. Results are grouped by path, severity and rule.

Outputs: two named YAMLs, `llm-output.txt`, `element-names.txt`, `element-requirements.txt`, `hadolint-rules.txt`, and (with a dataset) `scan-results.csv`.

`--baseline` is a diagnostic mode using section numbers instead of Gemma; it writes to a separate `baseline` directory and is not a substitute for the required LLM run.

## Testing and CI
```sh
python -m pytest -v
 git config core.hooksPath .githooks
```
There are 13 unit tests, one per required function. Gemma and Hadolint are mocked in unit tests. GitHub Actions runs on pushes and pull requests; it cannot observe local `git pull`. The optional local hooks run tests after merges (including fast-forward pulls) or rewrites (rebases). An already-up-to-date pull may not trigger a hook. For that case use `git pull && python -m pytest -v`.

## Build executable
```sh
python -m PyInstaller --onedir --name docker-cis-analyzer --collect-all transformers --collect-all tokenizers --collect-all sentencepiece main.py
./dist/docker-cis-analyzer/docker-cis-analyzer docker-cis-v0.pdf docker-cis-v1.pdf
```
Build on the target OS/architecture. The model weights remain external and the dataset is optional. Upload the entire onedir distribution as a release ZIP if needed, not just its launcher. The build command is provided but the frozen executable has not been verified in the preparation environment.

## Current limitations
Gemma-3-1B may occasionally assign requirements to incorrect key data elements, resulting in false positives during comparison.
Requirement comparisons focus on recommendation titles rather than changes to the full descriptive text.


