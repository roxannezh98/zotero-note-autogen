#!/usr/bin/env python3
"""
Create or update thesis-reading notes for Zotero collection items.

The script uses Zotero Web API for library access. If LLM generation is enabled,
it calls an OpenAI-compatible Chat Completions endpoint.
"""

import argparse
import html
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_CONFIG = {
    "zotero_api_key": "",
    "zotero_library_id": "",
    "collection_name": "",
    "insecure_tls": False,
    "dry_run": True,
    "update_existing_notes": False,
    "llm_enabled": False,
    "llm_api_key": "",
    "llm_base_url": "https://api.openai.com/v1",
    "llm_model": "gpt-4.1-mini",
    "llm_temperature": 0.2,
    "fulltext_dir": "fulltext",
    "max_fulltext_chars": 12000,
    "note_language": "English",
    "research_topic": "my research topic",
    "review_output_path": "literature_review.md",
    "review_title": "Literature Review",
    "review_focus": "speech recognition",
    "review_max_sources": 60,
    "review_max_abstract_chars": 1600,
    "review_max_fulltext_chars_per_item": 2500,
    "headings": [
        "Key Findings",
        "Methods and Contributions",
        "Experimental Design",
        "Experimental Procedure",
        "Figures and Tables",
        "Relevant Insights",
    ],
}

PLACEHOLDER_VALUES = {
    "PASTE_YOUR_ZOTERO_API_KEY_HERE",
    "YOUR_ZOTERO_LIBRARY_ID",
    "PASTE_YOUR_LLM_API_KEY_HERE",
}

TARGET_ITEM_TYPES = {
    "journalArticle",
    "conferencePaper",
    "book",
    "bookSection",
    "thesis",
    "report",
    "preprint",
}

DEFAULT_HEADINGS = DEFAULT_CONFIG["headings"]


class ZoteroClient:
    def __init__(self, api_key, library_id, insecure_tls=False):
        self.base_url = f"https://api.zotero.org/users/{library_id}"
        self.headers = {
            "Zotero-API-Version": "3",
            "Zotero-API-Key": api_key,
        }
        self.context = ssl._create_unverified_context() if insecure_tls else ssl.create_default_context()

    def request(self, path, method="GET", payload=None, extra_headers=None):
        headers = dict(self.headers)
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if extra_headers:
            headers.update(extra_headers)

        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(self.base_url + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=45, context=self.context) as response:
                text = response.read().decode("utf-8", errors="replace")
                return response.status, text, dict(response.headers)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Zotero API {method} {path} failed: HTTP {exc.code}: {body}") from exc

    def get_all_json(self, path):
        start = 0
        limit = 100
        results = []
        while True:
            sep = "&" if "?" in path else "?"
            _, text, _ = self.request(f"{path}{sep}format=json&include=data&limit={limit}&start={start}")
            batch = json.loads(text)
            results.extend(batch)
            if len(batch) < limit:
                return results
            start += limit


class LLMClient:
    def __init__(self, api_key, base_url, model, temperature=0.2, insecure_tls=False):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.context = ssl._create_unverified_context() if insecure_tls else ssl.create_default_context()

    def complete(self, system_prompt, user_prompt):
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=data,
            method="POST",
            headers=headers,
        )
        try:
            with urllib.request.urlopen(req, timeout=90, context=self.context) as response:
                body = json.loads(response.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LLM API failed: HTTP {exc.code}: {body}") from exc

        return body["choices"][0]["message"]["content"].strip()


def load_config(path):
    config = dict(DEFAULT_CONFIG)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        config.update(loaded)
    return config


def creator_name(creator):
    if creator.get("name"):
        return creator["name"]
    parts = [creator.get("firstName", ""), creator.get("lastName", "")]
    return " ".join(part for part in parts if part).strip()


def item_creators(item_data):
    names = []
    for creator in item_data.get("creators", []):
        if creator.get("creatorType") == "editor":
            continue
        name = creator_name(creator)
        if name:
            names.append(name)
    return "; ".join(names)


def creator_last_name(creator):
    if creator.get("lastName"):
        return creator["lastName"]
    if creator.get("name"):
        return creator["name"]
    name = creator_name(creator)
    return name.split()[-1] if name else "Unknown"


def item_year(item_data):
    date = item_data.get("date", "")
    for token in date.replace("/", " ").replace("-", " ").split():
        if token.isdigit() and len(token) == 4:
            return token
    return "n.d."


def in_text_citation(item_data):
    authors = [creator for creator in item_data.get("creators", []) if creator.get("creatorType") != "editor"]
    year = item_year(item_data)
    if not authors:
        return f'("{item_data.get("title", "Untitled")}", {year})'
    if len(authors) == 1:
        return f"({creator_last_name(authors[0])}, {year})"
    if len(authors) == 2:
        return f"({creator_last_name(authors[0])} & {creator_last_name(authors[1])}, {year})"
    return f"({creator_last_name(authors[0])} et al., {year})"


def reference_entry(item_data):
    authors = item_creators(item_data) or "Unknown author"
    year = item_year(item_data)
    title = item_data.get("title", "Untitled")
    venue = item_data.get("publicationTitle") or item_data.get("proceedingsTitle") or item_data.get("publisher") or ""
    doi = item_data.get("DOI", "")
    url = item_data.get("url", "")
    tail = doi or url
    parts = [f"{authors} ({year}). {title}."]
    if venue:
        parts.append(venue + ".")
    if tail:
        parts.append(tail)
    return " ".join(parts)


def resolve_collection_key(zotero, collection_name):
    collections = zotero.get_all_json("/collections")
    matches = [
        collection
        for collection in collections
        if collection.get("data", {}).get("name", "").strip() == collection_name.strip()
    ]
    if len(matches) == 1:
        return matches[0]["data"]["key"]
    if len(matches) > 1:
        keys = ", ".join(collection["data"]["key"] for collection in matches)
        raise RuntimeError(f'Multiple collections named "{collection_name}" found: {keys}')

    available = sorted(collection.get("data", {}).get("name", "") for collection in collections)
    preview = ", ".join(name for name in available if name)[:800]
    raise RuntimeError(f'Collection "{collection_name}" not found. Available collections include: {preview}')


def config_headings(config):
    headings = config.get("headings") or DEFAULT_HEADINGS
    if not isinstance(headings, list) or not all(isinstance(heading, str) for heading in headings):
        raise RuntimeError("Config value 'headings' must be a list of strings.")
    return [heading.strip() for heading in headings if heading.strip()]


def template_marker(config):
    return config_headings(config)[1]


def find_template_note(children, config):
    marker = template_marker(config)
    for child in children:
        data = child.get("data", {})
        if data.get("itemType") == "note" and marker in data.get("note", ""):
            return child
    return None


def build_empty_note(item, config):
    data = item["data"]
    note = [f'<div data-schema-version="9"><h1>{html.escape(data.get("title", ""))}</h1>']
    note.append(f'<p>{html.escape(data.get("date", ""))},</p>')
    note.append(f"<p>{html.escape(item_creators(data))}</p>")
    for heading in config_headings(config):
        note.append(f"<h2>{heading}</h2>")
    note.append("</div>")
    return "\n".join(note)


def optional_fulltext(item_key, config):
    directory = config.get("fulltext_dir") or ""
    if not directory:
        return ""
    path = os.path.join(directory, f"{item_key}.txt")
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return handle.read()[: int(config.get("max_fulltext_chars", 12000))]


def optional_review_fulltext(item_key, config):
    text = optional_fulltext(item_key, config)
    return text[: int(config.get("review_max_fulltext_chars_per_item", 2500))]


def build_llm_prompts(item, fulltext, config):
    data = item["data"]
    headings = config_headings(config)
    metadata = {
        "key": data.get("key", ""),
        "itemType": data.get("itemType", ""),
        "title": data.get("title", ""),
        "date": data.get("date", ""),
        "creators": item_creators(data),
        "publication": data.get("publicationTitle") or data.get("proceedingsTitle") or "",
        "doi": data.get("DOI", ""),
        "url": data.get("url", ""),
        "abstract": data.get("abstractNote", ""),
        "tags": [tag.get("tag", "") for tag in data.get("tags", [])],
    }

    language = config.get("note_language", "English")
    topic = config.get("research_topic", "my research topic")
    heading_text = ", ".join(headings)
    system_prompt = (
        f"You are a careful academic reading assistant. Write the note in {language}. "
        "Use only the provided Zotero metadata, abstract, and optional full-text snippet. "
        "Do not invent details that are not supported by the source. If evidence is limited, say so. "
        "Return Zotero-note-compatible HTML only, without Markdown fences."
    )
    user_prompt = f"""
Generate a detailed academic reading note for this Zotero item.

Requirements:
1. Output exactly one <div data-schema-version="9">...</div>.
2. Start with <h1>Title</h1>, then one paragraph for date, then one paragraph for authors.
3. Include these <h2> headings in this exact order: {heading_text}.
4. Under each heading, write 3-5 bullet points with <ul><li>...</li></ul>.
5. In "{headings[-1]}", explain how this paper relates to: {topic}.
6. Do not quote long passages. Do not output a bibliography.

Metadata:
{json.dumps(metadata, ensure_ascii=False, indent=2)}

Optional full-text snippet:
{fulltext if fulltext else "No full-text snippet is available. Use only metadata and abstract, and mention the limitation where relevant."}
""".strip()
    return system_prompt, user_prompt


def source_record(item, config):
    data = item["data"]
    abstract = data.get("abstractNote", "")
    max_abstract = int(config.get("review_max_abstract_chars", 1600))
    return {
        "item_key": data.get("key", ""),
        "in_text_citation": in_text_citation(data),
        "reference": reference_entry(data),
        "title": data.get("title", ""),
        "year": item_year(data),
        "authors": item_creators(data),
        "venue": data.get("publicationTitle") or data.get("proceedingsTitle") or "",
        "doi": data.get("DOI", ""),
        "url": data.get("url", ""),
        "abstract": abstract[:max_abstract],
        "fulltext_snippet": optional_review_fulltext(data.get("key", ""), config),
    }


def build_review_prompts(sources, config):
    language = config.get("note_language", "English")
    title = config.get("review_title", "Literature Review")
    focus = config.get("review_focus") or config.get("research_topic", "the research topic")
    allowed_citations = sorted({source["in_text_citation"] for source in sources})
    system_prompt = (
        f"You are a careful academic literature-review writer. Write in {language}. "
        "Use only the provided source records. Do not invent studies, results, datasets, or claims. "
        "Every substantive claim about prior work must include an in-text citation copied exactly from the allowed citation list. "
        "Return Markdown only."
    )
    user_prompt = f"""
Write a literature review in Markdown.

Review title: {title}
Review focus: {focus}

Requirements:
1. Start with a level-1 Markdown title.
2. Organize the review with clear level-2 sections.
3. Synthesize sources by theme rather than summarizing one paper at a time.
4. Use in-text citations exactly as provided, for example: {", ".join(allowed_citations[:6])}.
5. Do not cite sources that are not in the source records.
6. Do not create a References section; the script will append it automatically.
7. If the evidence is mostly abstracts or snippets, state that limitation briefly.

Allowed citations:
{json.dumps(allowed_citations, ensure_ascii=False, indent=2)}

Source records:
{json.dumps(sources, ensure_ascii=False, indent=2)}
""".strip()
    return system_prompt, user_prompt


def append_references(markdown, sources):
    seen = set()
    refs = []
    for source in sorted(sources, key=lambda row: (row.get("year", ""), row.get("title", ""))):
        ref = source["reference"]
        if ref not in seen:
            seen.add(ref)
            refs.append(ref)
    return markdown.rstrip() + "\n\n## References\n\n" + "\n".join(f"- {ref}" for ref in refs) + "\n"


def write_literature_review(llm, items, config):
    if not llm:
        raise RuntimeError("Literature review mode requires llm_enabled=true and a valid LLM API key.")
    max_sources = int(config.get("review_max_sources", 60))
    top_items = [item for item in items if item.get("data", {}).get("itemType") in TARGET_ITEM_TYPES]
    top_items = sorted(top_items, key=lambda item: (item["data"].get("date", ""), item["data"].get("title", "")))
    sources = [source_record(item, config) for item in top_items[:max_sources]]
    system_prompt, user_prompt = build_review_prompts(sources, config)
    markdown = llm.complete(system_prompt, user_prompt)
    final_markdown = append_references(markdown, sources)
    output_path = config.get("review_output_path") or "literature_review.md"
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(final_markdown)
    print(f"wrote literature review: {output_path} sources={len(sources)}")
    return output_path


def ensure_html_note(candidate, fallback, config):
    text = candidate.strip()
    if "<div" not in text or "</div>" not in text:
        return fallback
    if not all(heading in text for heading in config_headings(config)):
        return fallback
    return text


def create_or_update_note(zotero, item, existing_note, note_html, update_existing, dry_run):
    data = item["data"]
    key = data["key"]
    title = data.get("title", "")
    if existing_note and not update_existing:
        print(f"skip existing note: {key} {title}")
        return "skipped"

    if dry_run:
        action = "would update" if existing_note else "would create"
        print(f"{action} note: {key} {title}")
        return "planned"

    if existing_note:
        note_key = existing_note["data"]["key"]
        _, text, _ = zotero.request(f"/items/{note_key}")
        note_data = json.loads(text)["data"]
        version = note_data["version"]
        note_data["note"] = note_html
        zotero.request(
            f"/items/{note_key}",
            method="PUT",
            payload=note_data,
            extra_headers={"If-Unmodified-Since-Version": str(version)},
        )
        print(f"updated note: {key} {title}")
        return "updated"

    payload = [{"itemType": "note", "parentItem": key, "note": note_html}]
    zotero.request("/items", method="POST", payload=payload)
    print(f"created note: {key} {title}")
    return "created"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without writing.")
    parser.add_argument("--write", action="store_true", help="Override config and write notes.")
    parser.add_argument("--update-existing", action="store_true", help="Overwrite existing matching notes.")
    parser.add_argument("--literature-review", action="store_true", help="Generate a Markdown literature review from the collection.")
    args = parser.parse_args()

    config = load_config(args.config)
    if args.dry_run:
        config["dry_run"] = True
    if args.write:
        config["dry_run"] = False
    if args.update_existing:
        config["update_existing_notes"] = True

    required = ["zotero_api_key", "zotero_library_id", "collection_name"]
    missing = [
        key
        for key in required
        if not str(config.get(key, "")).strip() or str(config.get(key, "")).strip() in PLACEHOLDER_VALUES
    ]
    if missing:
        print(f"Missing config values: {', '.join(missing)}", file=sys.stderr)
        return 2

    if config.get("llm_enabled") and (
        not str(config.get("llm_api_key", "")).strip()
        or str(config.get("llm_api_key", "")).strip() in PLACEHOLDER_VALUES
    ):
        print("llm_enabled is true, but llm_api_key is empty.", file=sys.stderr)
        return 2

    zotero = ZoteroClient(
        config["zotero_api_key"],
        config["zotero_library_id"],
        bool(config.get("insecure_tls")),
    )
    llm = None
    if config.get("llm_enabled"):
        llm = LLMClient(
            config["llm_api_key"],
            config["llm_base_url"],
            config["llm_model"],
            float(config.get("llm_temperature", 0.2)),
            bool(config.get("insecure_tls")),
        )

    collection_key = resolve_collection_key(zotero, config["collection_name"])
    items = zotero.get_all_json(f"/collections/{urllib.parse.quote(collection_key)}/items")

    if args.literature_review:
        write_literature_review(llm, items, config)
        return 0

    top_items = [item for item in items if item.get("data", {}).get("itemType") in TARGET_ITEM_TYPES]

    counts = {"created": 0, "updated": 0, "skipped": 0, "planned": 0}
    for item in top_items:
        key = item["data"]["key"]
        children = zotero.get_all_json(f"/items/{key}/children")
        existing_note = find_template_note(children, config)

        fallback = build_empty_note(item, config)
        note_html = fallback
        if llm and (not existing_note or config.get("update_existing_notes")):
            system_prompt, user_prompt = build_llm_prompts(item, optional_fulltext(key, config), config)
            generated = llm.complete(system_prompt, user_prompt)
            note_html = ensure_html_note(generated, fallback, config)
            time.sleep(0.5)

        result = create_or_update_note(
            zotero,
            item,
            existing_note,
            note_html,
            bool(config.get("update_existing_notes")),
            bool(config.get("dry_run")),
        )
        counts[result] = counts.get(result, 0) + 1

    print(
        f'done: collection="{config["collection_name"]}" key={collection_key} '
        f'total_top_items={len(top_items)} created={counts.get("created", 0)} '
        f'updated={counts.get("updated", 0)} skipped={counts.get("skipped", 0)} '
        f'planned={counts.get("planned", 0)} dry_run={config.get("dry_run")}'
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
