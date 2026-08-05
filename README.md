# Zotero Note Autogen

Automatically create structured reading notes for new items in a Zotero collection.

Researchers often collect papers faster than they can read and organize them. Zotero is excellent for saving references, but creating the same reading-note structure for every new paper is repetitive, easy to forget, and hard to keep consistent across a growing library. Zotero Note Autogen turns a collection into a lightweight reading workflow: it detects new papers, creates a consistent note template, and can optionally use an OpenAI-compatible language model to draft detailed notes from metadata, abstracts, and local full-text snippets.

![Workflow overview](docs/assets/workflow.svg)

## Benefits

- Save time by automatically creating notes for every new item in a collection.
- Keep reading notes consistent across papers, projects, and literature reviews.
- Avoid browser automation: the script uses Zotero's Web API directly.
- Start safely in dry-run mode before writing anything to Zotero.
- Use template-only mode for manual reading, or LLM mode for first-pass summaries.
- Customize note headings, note language, research topic, and model provider.

![Generated note preview](docs/assets/note-preview.png)
<img width="852" height="805" alt="image" src="https://github.com/user-attachments/assets/bd406462-4161-48a6-b219-1dea5923fafc" />


The tool can work in two modes:

- **Template mode:** create an empty structured note under each new Zotero item.
- **LLM mode:** call an OpenAI-compatible language model API to generate a filled reading note from metadata, abstract, and optional local full text.
- **Literature review mode:** generate a Markdown literature review from all items in a collection, with author-year in-text citations and an appended References section.

![Configuration preview](docs/assets/config-preview.svg)

## What It Creates

Each note uses this structure:

```markdown
# Title
Date,
Authors

## Key Findings
## Methods and Contributions
## Experimental Design
## Experimental Procedure
## Figures and Tables
## Relevant Insights
```

Zotero notes are stored as HTML internally, so the script writes HTML that mirrors this Markdown structure.

## Requirements

- Python 3.9+
- Zotero Web API key with write permission
- Optional: OpenAI-compatible LLM API key

No third-party Python packages are required.

## Quick Start

```bash
cp config.example.json config.json
```

Edit `config.json`:

```json
{
  "zotero_api_key": "PASTE_YOUR_ZOTERO_API_KEY_HERE",
  "zotero_library_id": "YOUR_ZOTERO_LIBRARY_ID",
  "collection_name": "speech recognition",
  "dry_run": true,
  "llm_enabled": false,
  "note_language": "English",
  "research_topic": "speech recognition"
}
```

`zotero_library_id` is required by the Zotero Web API. For a personal library, you can find it on Zotero's API key/settings page; for a group library, use the group library ID.

Preview:

```bash
python3 zotero_note_autogen.py --dry-run
```

Create notes:

```bash
python3 zotero_note_autogen.py
```

## Enable LLM Generation

Set:

```json
{
  "llm_enabled": true,
  "llm_api_key": "PASTE_YOUR_LLM_API_KEY_HERE",
  "llm_base_url": "https://api.openai.com/v1",
  "llm_model": "gpt-4.1-mini",
  "note_language": "English",
  "research_topic": "speech recognition"
}
```

Then run:

```bash
python3 zotero_note_autogen.py
```

## Generate A Literature Review

Set LLM generation values in `config.json`:

```json
{
  "llm_enabled": true,
  "llm_api_key": "PASTE_YOUR_LLM_API_KEY_HERE",
  "review_output_path": "literature_review.md",
  "review_title": "Literature Review",
  "review_focus": "speech recognition"
}
```

Then run:

```bash
python3 zotero_note_autogen.py --literature-review
```

The script will:

- read all top-level literature items in the configured collection;
- build an allowed list of author-year in-text citations, such as `(Fohr & Illina, 2021)`;
- ask the LLM to synthesize the sources by theme in Markdown;
- require the model to use only the provided in-text citations;
- append a `## References` section automatically from Zotero metadata.

You can control the review size with:

```json
{
  "review_max_sources": 60,
  "review_max_abstract_chars": 1600,
  "review_max_fulltext_chars_per_item": 2500
}
```

## Optional Full Text

The Zotero Web API is good at metadata, but PDF full-text extraction is environment-specific. To keep this project simple and portable, you can optionally place extracted text files here:

```text
fulltext/ITEMKEY.txt
```

For example:

```text
fulltext/8N2EFIWT.txt
```

When present, the script includes that text in the model prompt.

## Customize The Note Template

Edit `headings` in `config.json`:

```json
"headings": [
  "Key Findings",
  "Methods and Contributions",
  "Experimental Design",
  "Experimental Procedure",
  "Figures and Tables",
  "Relevant Insights"
]
```

For Chinese notes, you can use:

```json
"note_language": "Chinese",
"research_topic": "中文 ASR 语音情感识别",
"headings": [
  "研究发现",
  "科研技术与创新点",
  "实验分组设计",
  "实验方法",
  "图表解析",
  "有趣的相关点"
]
```

## Safety

- `config.json` is ignored by git.
- By default `dry_run` is `true` in the example config.
- The script skips items that already have a note containing the second configured heading.
- Set `update_existing_notes` to `true` only when you want to overwrite matching notes.

## Important

Never commit your Zotero API key or LLM API key to GitHub.

For a full GitHub publishing flow, see [docs/github_project_flow.md](docs/github_project_flow.md).
