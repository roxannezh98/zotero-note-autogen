# GitHub Project Flow

## Project Intro

Zotero Note Autogen solves a simple but persistent research workflow problem: references accumulate quickly, while reading notes are usually created manually, inconsistently, or not at all. The project connects to a Zotero collection, finds new papers, and creates a reusable structured note for each item. When LLM mode is enabled, it can draft a first-pass academic reading note from Zotero metadata, abstracts, and optional full-text snippets. The result is a cleaner literature review workflow: less repetitive setup, more consistent notes, and faster movement from collecting papers to actually thinking about them.

Suggested short repository description:

```text
Automatically create structured Zotero reading notes, with optional OpenAI-compatible LLM summaries.
```

## 1. Create The Local Project

```bash
mkdir zotero-note-autogen
cd zotero-note-autogen
```

Add these files:

- `zotero_note_autogen.py`
- `config.example.json`
- `requirements.txt`
- `.gitignore`
- `LICENSE`
- `README.md`
- `docs/github_project_flow.md`

## 2. Configure Locally

```bash
cp config.example.json config.json
```

Edit `config.json`:

- `zotero_api_key`: Zotero Web API key with library write permission.
- `zotero_library_id`: personal library id or group library id. This is required by the Zotero Web API.
- `collection_name`: the collection to process, for example `speech recognition`.
- `llm_enabled`: `false` for empty template notes, `true` for model-generated notes.
- `llm_api_key`: the model API key when `llm_enabled` is true.
- `llm_base_url`: OpenAI-compatible API base URL.
- `llm_model`: model name.

Keep `config.json` private. It is ignored by `.gitignore`.

## 3. Test Without Writing

```bash
python3 zotero_note_autogen.py --dry-run
```

The output should show which Zotero items would be created or updated.

## 4. Create Empty Template Notes

Set:

```json
"llm_enabled": false,
"dry_run": false
```

Run:

```bash
python3 zotero_note_autogen.py
```

## 5. Generate Notes With A Model

Set:

```json
"llm_enabled": true,
"dry_run": false
```

Run:

```bash
python3 zotero_note_autogen.py
```

The script sends only bibliographic metadata, abstracts, and optional local full-text snippets to the model.

Use an OpenAI-compatible endpoint:

```json
"llm_base_url": "https://api.openai.com/v1",
"llm_model": "gpt-4.1-mini"
```

Other providers can work if they implement `/chat/completions` with the same request and response shape.

## 6. Add Optional Full Text

Create a folder named `fulltext/`.

For any Zotero item key, add a text file:

```text
fulltext/ITEMKEY.txt
```

The script will include that text snippet in the prompt.

## 7. Generate A Literature Review

Enable LLM mode and set:

```json
"review_output_path": "literature_review.md",
"review_title": "Literature Review",
"review_focus": "speech recognition"
```

Run:

```bash
python3 zotero_note_autogen.py --literature-review
```

The generated Markdown includes author-year in-text citations and an automatically appended `## References` section.

## 8. Publish To GitHub

Create an empty GitHub repository first. Suggested repository name:

```text
zotero-note-autogen
```

Then run:

```bash
git init
git add .
git commit -m "Initial Zotero note autogen tool"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/zotero-note-autogen.git
git push -u origin main
```

## 9. Release Checklist

- Confirm `config.json` is not committed.
- Confirm README has setup instructions.
- Confirm the default language and headings are English.
- Run `python3 -m py_compile zotero_note_autogen.py`.
- Run `python3 zotero_note_autogen.py --dry-run`.
- Add screenshots or a short demo GIF if desired.
