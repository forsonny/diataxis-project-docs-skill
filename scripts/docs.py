#!/usr/bin/env python3
"""Generate a Diataxis docs site and synchronized machine-readable exports.

Python 3.10+, PyYAML and markdown-it-py. This program never runs commands found
in documentation, scans application code, fetches URLs, or publishes a site.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile
from urllib.parse import quote, unquote, urlsplit, urlunsplit

try:
    import yaml
    from markdown_it import MarkdownIt
    from markdown_it.rules_inline.backticks import backtick
except ImportError as exc:
    raise SystemExit("Missing documentation dependency. Install this package's requirements.txt in your chosen Python environment. " + str(exc))

VERSION = "1.0"
OWNER_FILE = ".diataxis-generated.json"
EXPORT_FILES = {"manifest.json", "manifest.yaml", "content.json", "content.yaml"}
FIELDS = {"id", "title", "type", "summary", "audience", "status", "sources", "related"}
TYPES = {"index": None, "tutorial": "tutorials", "how-to": "how-to", "reference": "reference", "explanation": "explanation"}
TYPE_NAMES = {"index": "Home", "tutorial": "Tutorials", "how-to": "How-to guides", "reference": "Reference", "explanation": "Explanation"}
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PLACEHOLDER_RE = re.compile(r"\{\{[^{}\n]+\}\}|\b(?:TODO|TBD|FIXME)\b")


class DocsError(Exception):
    pass


class UniqueLoader(yaml.SafeLoader):
    """Safe YAML with duplicate-key rejection, including merged mappings."""


def unique_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            if key in result:
                raise DocsError(f"Duplicate YAML key: {key!r}")
            result[key] = loader.construct_object(value_node, deep=deep)
        except TypeError as exc:
            raise DocsError("YAML mapping keys must be scalar values") from exc
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def read_yaml(text, label):
    try:
        return yaml.load(text, Loader=UniqueLoader)
    except (yaml.YAMLError, DocsError) as exc:
        raise DocsError(f"{label}: invalid YAML: {exc}") from exc


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(text):
    return text.encode("utf-8")


def json_bytes(value):
    return encoded(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def yaml_bytes(value):
    return encoded(yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=100))


def relative_path(value, label):
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise DocsError(f"{label}: expected a nonempty POSIX relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in (".", "..") for part in value.split("/")) or str(path) != value:
        raise DocsError(f"{label}: path must be canonical and stay inside its root: {value!r}")
    if ":" in value or any(ord(c) < 32 for c in value):
        raise DocsError(f"{label}: unsupported path characters: {value!r}")
    return path


def contained_path(root, relative, label, must_exist=False):
    relative_path(relative, label)
    path = root
    for part in PurePosixPath(relative).parts:
        path = path / part
        if path.is_symlink():
            raise DocsError(f"{label}: symbolic links are not supported: {relative}")
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise DocsError(f"{label}: path escapes its root") from exc
    if must_exist and not path.is_file():
        raise DocsError(f"{label}: file does not exist: {relative}")
    return path


def resources():
    here = Path(__file__).resolve().parent
    return here.parent / "assets" if here.name == "scripts" else here


def get_roots(repo_arg):
    repo = Path(repo_arg).expanduser().resolve()
    if not repo.is_dir():
        raise DocsError(f"Repository directory does not exist: {repo}")
    docs = repo / "docs"
    if docs.is_symlink():
        raise DocsError("docs/ must not be a symbolic link")
    return repo, docs


def require_string(value, label, nonempty=True):
    if not isinstance(value, str) or (nonempty and not value.strip()):
        raise DocsError(f"{label}: expected {'a nonempty' if nonempty else 'a'} string")
    if "\x00" in value:
        raise DocsError(f"{label}: NUL characters are not supported")


def string_list(value, label, nonempty_items=True):
    if not isinstance(value, list):
        raise DocsError(f"{label}: expected an array")
    for item in value:
        require_string(item, label, nonempty_items)
    if len(value) != len(set(value)):
        raise DocsError(f"{label}: duplicate items are not allowed")


def located_backtick(state, silent):
    """Retain source positions before code spans normalize their line breaks."""
    start, count = state.pos, len(state.tokens)
    matched = backtick(state, silent)
    if matched and not silent and len(state.tokens) > count:
        token = state.tokens[-1]
        if token.type == "code_inline":
            token.meta["source_span"] = (start, state.pos)
    return matched


def parser():
    md = MarkdownIt("commonmark", {"html": False, "breaks": False}).enable("table")
    md.inline.ruler.at("backticks", located_backtick)
    # Parse every link, then validate explicitly. No unsupported scheme reaches HTML.
    md.validateLink = lambda url: True
    return md


def inline_text(token):
    if not token.children:
        return token.content
    parts = []
    for child in token.children:
        if child.type in ("text", "code_inline", "image"):
            parts.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return re.sub(r"[ \t]+", " ", "".join(parts)).strip()


def heading_slug(text):
    slug = re.sub(r"[^\w\s-]", "", text.lower(), flags=re.UNICODE)
    return re.sub(r"[\s]+", "-", slug).strip("-") or "section"


def walk_tokens(tokens):
    for token in tokens:
        yield token
        if token.children:
            yield from walk_tokens(token.children)


def yaml_placeholder_warnings(text, label, first_line=1, fields=None):
    """Inspect scalar values, retaining source positions and ignoring comments."""
    loader = UniqueLoader(text)
    try:
        root = loader.get_single_node()
        if fields is not None and isinstance(root, yaml.MappingNode):
            loader.flatten_mapping(root)
            pending = [value for key, value in root.value if key.value in fields]
        else:
            pending = [root]
        seen = set()
        warnings = []
        while pending:
            node = pending.pop(0)
            if node is None or id(node) in seen:
                continue
            seen.add(id(node))
            if isinstance(node, yaml.MappingNode):
                loader.flatten_mapping(node)
                pending[0:0] = [value for _, value in node.value]
            elif isinstance(node, yaml.SequenceNode):
                pending[0:0] = node.value
            elif isinstance(node, yaml.ScalarNode) and node.tag == "tag:yaml.org,2002:str":
                source = text[node.start_mark.index:node.end_mark.index]
                cursor = 0
                for match in PLACEHOLDER_RE.finditer(node.value):
                    position = source.find(match.group(0), cursor)
                    lineno = first_line + node.start_mark.line
                    if position >= 0:
                        lineno += source[:position].count("\n")
                        cursor = position + len(match.group(0))
                    warnings.append(f"{label}: line {lineno}: unresolved authoring placeholder {match.group(0)!r}")
        return warnings
    finally:
        loader.dispose()


def prose_placeholder_warnings(tokens, label, first_line):
    """Scan rendered prose, not code; map literal markers back to source lines."""
    warnings = []

    def scan(children, source, line):
        # Mask code in fallback searches so identical prose/code markers do not
        # send a diagnostic to an example's line.
        searchable = list(source)
        for child in children:
            if child.type == "code_inline" and "source_span" in child.meta:
                start, end = child.meta["source_span"]
                searchable[start:end] = ["\n" if char == "\n" else " " for char in source[start:end]]
        searchable = "".join(searchable)
        cursor = 0
        for child in children:
            if child.type == "code_inline":
                cursor = child.meta.get("source_span", (cursor, cursor))[1]
            elif child.type in ("softbreak", "hardbreak"):
                position = source.find("\n", cursor)
                if position >= 0:
                    cursor = position + 1
            elif child.type in ("text", "image"):
                position = searchable.find(child.content, cursor)
                if child.type == "image":
                    nested_line = line + source[:position].count("\n") if position >= 0 else line
                    scan(child.children or [], child.content, nested_line)
                else:
                    for match in PLACEHOLDER_RE.finditer(child.content):
                        matched_at = position + match.start() if position >= 0 else searchable.find(match.group(0), cursor)
                        location = ""
                        if matched_at >= 0:
                            lineno = line + source.count("\n", 0, matched_at)
                            location = f": line {lineno}"
                            cursor = matched_at + len(match.group(0))
                        warnings.append(f"{label}{location}: unresolved authoring placeholder {match.group(0)!r}")
                if position >= 0:
                    cursor = position + len(child.content)

    mapped_line = 0
    for token in tokens:
        if token.map is not None:
            mapped_line = token.map[0]
        if token.type == "inline":
            scan(token.children or [], token.content, first_line + mapped_line)
    return warnings


def load_model(repo, docs, strict):
    config_path = contained_path(docs, "docs.yaml", "configuration", True)
    config_text = config_path.read_text(encoding="utf-8")
    config = read_yaml(config_text, "docs/docs.yaml")
    if not isinstance(config, dict) or set(config) != {"schema_version", "project", "pages"}:
        raise DocsError("docs/docs.yaml must contain exactly schema_version, project, and pages")
    if config["schema_version"] != VERSION:
        raise DocsError('docs/docs.yaml: schema_version must be the quoted string "1.0"')
    project = config["project"]
    if not isinstance(project, dict) or set(project) != {"name", "description"}:
        raise DocsError("project must contain exactly name and description")
    require_string(project["name"], "project.name")
    require_string(project["description"], "project.description", False)
    string_list(config["pages"], "pages")
    if not config["pages"] or "index.md" not in config["pages"]:
        raise DocsError("pages must explicitly include index.md")
    warnings = yaml_placeholder_warnings(config_text, "docs/docs.yaml", fields={"project"})
    pages = []
    by_path = {}
    by_id = {}
    md = parser()
    for name in config["pages"]:
        source = contained_path(docs, name, "page", True)
        if not name.endswith(".md"):
            raise DocsError(f"{name}: page paths must end in .md")
        raw = source.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DocsError(f"{name}: expected UTF-8 text") from exc
        lines = text.splitlines(keepends=True)
        if not lines or lines[0].strip() != "---":
            raise DocsError(f"{name}: missing YAML frontmatter")
        end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
        if end is None:
            raise DocsError(f"{name}: unclosed YAML frontmatter")
        frontmatter = "".join(lines[1:end])
        meta = read_yaml(frontmatter, name)
        if not isinstance(meta, dict) or set(meta) != FIELDS:
            raise DocsError(f"{name}: frontmatter must contain exactly {', '.join(sorted(FIELDS))}")
        for key in ("id", "title", "type", "summary", "status"):
            require_string(meta[key], f"{name}: {key}")
        if not ID_RE.fullmatch(meta["id"]):
            raise DocsError(f"{name}: id must use lowercase letters, digits and single hyphens")
        if meta["id"] in by_id:
            raise DocsError(f"{name}: duplicate id {meta['id']!r}")
        if meta["type"] not in TYPES:
            raise DocsError(f"{name}: unknown documentation type {meta['type']!r}")
        expected = TYPES[meta["type"]]
        if (expected is None and name != "index.md") or (expected is not None and PurePosixPath(name).parts[0] != expected):
            raise DocsError(f"{name}: type/path mismatch; {meta['type']} belongs in {expected or 'index.md'}")
        if meta["status"] not in ("draft", "verified", "needs-review"):
            raise DocsError(f"{name}: invalid status")
        for key in ("audience", "sources", "related"):
            string_list(meta[key], f"{name}: {key}")
        if not meta["audience"]:
            raise DocsError(f"{name}: audience must identify at least one reader")
        for path in meta["sources"]:
            contained_path(repo, path, f"{name}: evidence source", True)
        if meta["status"] != "verified":
            warnings.append(f"{name}: status is {meta['status']}")
        elif meta["type"] != "index" and not meta["sources"]:
            warnings.append(f"{name}: verified page has no repository evidence in sources")
        raw_body = "".join(lines[end + 1:])
        body = raw_body.lstrip("\r\n")
        body_first_line = end + 2 + raw_body[:len(raw_body) - len(body)].count("\n")
        if not body.strip():
            raise DocsError(f"{name}: empty body")
        warnings.extend(yaml_placeholder_warnings(frontmatter, name, first_line=2))
        tokens = md.parse(body)
        warnings.extend(prose_placeholder_warnings(tokens, name, body_first_line))
        headings = []
        used_anchors = {"main-content", "doc-search", "search-status", "search-results"}
        for i, token in enumerate(tokens):
            if token.type == "heading_open":
                title = inline_text(tokens[i + 1])
                base = heading_slug(title)
                anchor = base
                suffix = 2
                while anchor in used_anchors:
                    anchor = f"{base}-{suffix}"
                    suffix += 1
                used_anchors.add(anchor)
                token.attrSet("id", anchor)
                headings.append({"level": int(token.tag[1:]), "text": title, "id": anchor})
        h1_count = sum(heading["level"] == 1 for heading in headings)
        if h1_count == 0:
            warnings.append(f"{name}: page body has no level-1 (#) heading")
        elif h1_count > 1:
            warnings.append(f"{name}: page body has multiple level-1 (#) headings")
        record = {key: meta[key] for key in ("id", "title", "type", "summary", "audience", "status", "sources", "related")}
        record.update({"path": name, "html_path": str(PurePosixPath(name).with_suffix(".html")), "source_sha256": digest(raw), "headings": headings})
        page = {"record": record, "body_markdown": body, "raw": raw, "tokens": tokens}
        pages.append(page)
        by_path[name] = page
        by_id[meta["id"]] = page
    for directory in (name for name in TYPES.values() if name):
        category = docs / directory
        if category.is_symlink() or not category.is_dir():
            continue
        for parent, directories, filenames in os.walk(category, followlinks=False):
            directories[:] = sorted(name for name in directories if not (Path(parent) / name).is_symlink())
            for filename in sorted(filenames):
                path = Path(parent) / filename
                if path.suffix != ".md" or path.is_symlink() or not path.is_file():
                    continue
                name = path.relative_to(docs).as_posix()
                if name not in by_path:
                    warnings.append(f"{name}: Markdown file is not listed in docs/docs.yaml")
    media = {}
    for page in pages:
        record = page["record"]
        for ident in record["related"]:
            if ident not in by_id:
                raise DocsError(f"{record['path']}: related page id does not exist: {ident}")
            if ident == record["id"]:
                raise DocsError(f"{record['path']}: related must not contain this page's own id")
        for token in walk_tokens(page["tokens"]):
            attribute = "href" if token.type == "link_open" else "src" if token.type == "image" else None
            if attribute is None:
                continue
            target = token.attrGet(attribute) or ""
            rewritten = resolve_link(target, record["path"], by_path, docs, media, token.type == "image")
            token.attrSet(attribute, rewritten)
    if strict and warnings:
        raise DocsError("Strict validation failed:\n  " + "\n  ".join(warnings))
    return {"project": project, "pages": pages, "by_id": by_id, "media": media, "warnings": warnings, "parser": md}


def resolve_link(target, origin, by_path, docs, media, is_image):
    if any(ord(c) < 32 for c in target) or "\\" in target:
        raise DocsError(f"{origin}: unsupported link characters")
    if not target.strip():
        raise DocsError(f"{origin}: empty link target is not allowed")
    parsed = urlsplit(target)
    if parsed.scheme:
        if parsed.scheme.lower() not in ("http", "https", "mailto"):
            raise DocsError(f"{origin}: unsupported URL scheme in {target!r}")
        if is_image:
            raise DocsError(f"{origin}: use a local docs/media image so the site works offline")
        return target
    if parsed.netloc or parsed.path.startswith("/"):
        raise DocsError(f"{origin}: use a relative documentation link or explicit https URL: {target!r}")
    path_text = unquote(parsed.path)
    if "\\" in path_text or "\x00" in path_text:
        raise DocsError(f"{origin}: unsupported encoded path")
    if path_text:
        # Links may use ../ within docs; normalize explicitly without following symlinks.
        parts = list(PurePosixPath(origin).parent.parts)
        for part in path_text.split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if not parts:
                    raise DocsError(f"{origin}: link escapes docs/: {target!r}")
                parts.pop()
            else:
                parts.append(part)
        destination = "/".join(parts)
    else:
        destination = origin
    contained_path(docs, destination, f"{origin}: link", True)
    fragment = unquote(parsed.fragment)
    if destination in by_path and not is_image:
        anchors = {h["id"] for h in by_path[destination]["record"]["headings"]}
        if fragment and fragment not in anchors:
            raise DocsError(f"{origin}: missing anchor #{fragment} in {destination}")
        output = str(PurePosixPath(destination).with_suffix(".html"))
    elif destination.startswith("media/"):
        if fragment:
            raise DocsError(f"{origin}: fragments on media files are not supported")
        path = contained_path(docs, destination, f"{origin}: media", True)
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".pdf", ".txt", ".csv"):
            raise DocsError(f"{origin}: unsupported media extension: {destination}")
        if is_image and path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif"):
            raise DocsError(f"{origin}: expected a supported raster image: {destination}")
        media[destination] = path.read_bytes()
        output = destination
    else:
        raise DocsError(f"{origin}: link must target a listed Markdown page or docs/media file: {target!r}")
    relative = os.path.relpath(output, str(PurePosixPath(origin).parent)).replace(os.sep, "/")
    if not path_text and destination == origin:
        relative = ""
    return urlunsplit(("", "", quote(relative, safe="/"), parsed.query, parsed.fragment))


def site_page(page, model):
    record = page["record"]
    prefix = "../" * (len(PurePosixPath(record["html_path"]).parts) - 1)
    esc = html.escape
    href = lambda path: esc(quote(path, safe="/"), quote=True)
    nav = []
    for kind in TYPES:
        members = [p["record"] for p in model["pages"] if p["record"]["type"] == kind]
        if not members:
            continue
        links = []
        for member in members:
            current = ' aria-current="page"' if member["id"] == record["id"] else ""
            links.append(f'<li><a href="{href(prefix + member["html_path"])}"{current}>{esc(member["title"])}</a></li>')
        nav.append(f'<section class="nav-group"><h2>{TYPE_NAMES[kind]}</h2><ul>{"".join(links)}</ul></section>')
    body = model["parser"].renderer.render(page["tokens"], model["parser"].options, {})
    status = "" if record["status"] == "verified" else f'<p class="status" role="note">Documentation status: {esc(record["status"])}. Review the stated limitations before relying on this page.</p>'
    related = ""
    if record["related"]:
        items = []
        for ident in record["related"]:
            other = model["by_id"][ident]["record"]
            items.append(f'<li><a href="{href(prefix + other["html_path"])}">{esc(other["title"])}</a></li>')
        related = f'<section class="related"><h2>Related pages</h2><ul>{"".join(items)}</ul></section>'
    provenance = ""
    if record["sources"]:
        evidence = "".join(f'<li><code>{esc(path)}</code></li>' for path in record["sources"])
        provenance = f'<details class="provenance"><summary>Repository evidence</summary><p>These are source locations reviewed by the author. The build checks that files exist; it does not establish the accuracy of the page.</p><ul>{evidence}</ul></details>'
    return encoded(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(record['summary'], quote=True)}">
<title>{esc(record['title'])} | {esc(model['project']['name'])}</title>
<link rel="stylesheet" href="{prefix}assets/style.css">
<script src="{prefix}assets/search-data.js" defer></script>
<script src="{prefix}assets/app.js" defer></script>
</head>
<body data-root="{prefix}">
<a class="skip-link" href="#main-content">Skip to content</a>
<header class="site-header"><a class="brand" href="{prefix}index.html">{esc(model['project']['name'])}</a><span>Documentation</span></header>
<div class="layout">
<aside><details class="nav-drawer" open><summary>Browse documentation</summary><nav aria-label="Documentation">{''.join(nav)}</nav></details></aside>
<main id="main-content" tabindex="-1">
<section class="search" aria-label="Search documentation"><label for="doc-search">Search documentation</label><input id="doc-search" type="search" placeholder="Search titles and content" autocomplete="off"><p id="search-status" role="status" aria-live="polite"></p><ul id="search-results" hidden></ul><noscript><p>Use the navigation to browse every page. Search requires JavaScript.</p></noscript></section>
<article><p class="eyebrow">{TYPE_NAMES[record['type']]}</p>{status}{body}{related}{provenance}</article>
<footer><p><a href="{href(prefix + 'source/' + record['path'])}" download>Markdown source</a> <span aria-hidden="true">·</span> <a href="{prefix}manifest.json" download>Manifest JSON</a> <span aria-hidden="true">·</span> <a href="{prefix}manifest.yaml" download>Manifest YAML</a> <span aria-hidden="true">·</span> <a href="{prefix}content.json" download>Full JSON</a> <span aria-hidden="true">·</span> <a href="{prefix}content.yaml" download>Full YAML</a></p><p>Generated from canonical Markdown. Edit the source, then rebuild.</p></footer>
</main></div>
</body>
</html>
''')


def make_outputs(model):
    manifests = []
    contents = []
    search = []
    outputs = {}
    for page in model["pages"]:
        rec = page["record"]
        manifests.append(rec)
        contents.append({**rec, "body_markdown": page["body_markdown"]})
        text_parts = [inline_text(token) for token in page["tokens"] if token.type == "inline"]
        text_parts += [token.content for token in page["tokens"] if token.type in ("fence", "code_block")]
        search.append({"title": rec["title"], "summary": rec["summary"], "type": rec["type"], "path": quote(rec["html_path"], safe="/"), "headings": [heading["text"] for heading in rec["headings"]], "text": "\n".join(text_parts)})
        outputs["site/" + rec["html_path"]] = site_page(page, model)
        outputs["site/source/" + rec["path"]] = page["raw"]
    for kind, records in (("manifest", manifests), ("content", contents)):
        value = {"schema_version": VERSION, "project": model["project"], "pages": records}
        for suffix, data in (("json", json_bytes(value)), ("yaml", yaml_bytes(value))):
            name = f"{kind}.{suffix}"
            outputs[name] = data
            outputs["site/" + name] = data
    for name in ("style.css", "app.js"):
        path = resources() / "site" / name
        if not path.is_file() or path.is_symlink():
            raise DocsError(f"Bundled site asset is missing or unsupported: {path}")
        outputs["site/assets/" + name] = path.read_bytes()
    serialized = json.dumps(search, ensure_ascii=False, separators=(",", ":"))
    for char, replacement in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        serialized = serialized.replace(char, replacement)
    outputs["site/assets/search-data.js"] = encoded("window.DIATAXIS_SEARCH = " + serialized + ";\n")
    for name, data in model["media"].items():
        outputs["site/" + name] = data
    for path in sorted((resources() / "schemas").glob("*.json")):
        if path.is_symlink():
            raise DocsError("Bundled schemas must not be symbolic links")
        outputs["site/schemas/" + path.name] = path.read_bytes()
    return outputs


def owned_path(name):
    relative_path(name, "generated ownership record")
    if name not in EXPORT_FILES and not name.startswith("site/"):
        raise DocsError(f"Ownership record names a path outside generated outputs: {name}")


def load_ownership(docs):
    file = contained_path(docs, OWNER_FILE, "ownership record")
    if not file.exists():
        return {}
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise DocsError(f"Invalid generated ownership record: {exc}") from exc
    if not isinstance(data, dict) or set(data) != {"schema_version", "files"} or data["schema_version"] != VERSION or not isinstance(data["files"], dict):
        raise DocsError("Invalid generated ownership record structure")
    for name, value in data["files"].items():
        owned_path(name)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise DocsError(f"Invalid ownership hash for {name}")
    return data["files"]


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".diataxis-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def materialize(docs, outputs, check):
    owned = load_ownership(docs)
    state = json_bytes({"schema_version": VERSION, "files": {name: digest(data) for name, data in sorted(outputs.items())}})
    # Validate all target parents and collisions before the first write or deletion.
    stale = []
    for name in sorted(set(owned) | set(outputs)):
        owned_path(name)
        path = contained_path(docs, name, "generated output")
        for parent in path.parents:
            if parent == docs:
                break
            if parent.exists() and not parent.is_dir():
                raise DocsError(f"Output parent is not a directory: {parent}")
        if path.exists():
            if not path.is_file():
                raise DocsError(f"Generated output path is not a file: {name}")
            actual = path.read_bytes()
            if name not in owned:
                raise DocsError(f"Refusing to overwrite an unowned file: docs/{name}")
            if digest(actual) != owned[name]:
                raise DocsError(f"Generated file was edited manually: docs/{name}. Preserve your changes before rebuilding.")
        if name in outputs and (not path.exists() or path.read_bytes() != outputs[name]):
            stale.append(name)
        if name not in outputs and path.exists():
            stale.append(name + " (obsolete)")
    state_path = contained_path(docs, OWNER_FILE, "ownership record")
    if not state_path.exists() or state_path.read_bytes() != state:
        stale.append(OWNER_FILE)
    if check:
        if stale:
            raise DocsError("Generated outputs are stale or missing:\n  " + "\n  ".join(stale))
        return
    for name, data in sorted(outputs.items()):
        path = contained_path(docs, name, "generated output")
        if not path.exists() or path.read_bytes() != data:
            atomic_write(path, data)
    for name in sorted(set(owned) - set(outputs)):
        path = contained_path(docs, name, "obsolete generated output")
        if path.exists():
            path.unlink()
        site = docs / "site"
        if site in path.parents:
            parent = path.parent
            while parent != site:
                try:
                    parent.rmdir()
                except OSError:
                    break
                parent = parent.parent
    atomic_write(state_path, state)


def init_docs(repo, docs, project):
    require_string(project, "project")
    if docs.exists():
        raise DocsError("docs/ already exists. Preserve it and adopt the documented config/frontmatter in place; init never overwrites an existing directory.")
    asset_root = resources()
    paths = [asset_root / "requirements.txt", asset_root / "site/style.css", asset_root / "site/app.js"]
    schemas = sorted((asset_root / "schemas").glob("*.json"))
    if not {f"{name}.schema.json" for name in ("config", "page", "manifest", "content")} <= {path.name for path in schemas}:
        raise DocsError("Bundled schemas are missing")
    templates = sorted((asset_root / "templates").glob("*.md"))
    if not {f"{kind}.md" for kind in TYPES} <= {path.name for path in templates}:
        raise DocsError("Bundled templates are missing")
    for path in paths + schemas + templates:
        contained_path(asset_root, path.relative_to(asset_root).as_posix(), "Bundled resource", True)
    meta = {"id": "home", "title": project, "type": "index", "summary": f"Documentation for {project}.", "audience": ["project users", "contributors", "agents"], "status": "draft", "sources": [], "related": []}
    index = "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n\n# " + project.replace("\n", " ") + "\n\nThis documentation is a scaffold. Project behavior has not yet been documented or verified.\n\n## Start here\n\nReview the repository, identify the reader's immediate need, and add supported pages. Add a tutorial for a guided learning experience, a how-to guide for a concrete task, reference for exact facts, or explanation for context and decisions. Create only the sections the project needs.\n\n## Documentation status\n\nNo project commands or features are claimed by this scaffold. Replace this introduction with a repository-grounded overview and links to completed pages.\n"
    config = {"schema_version": VERSION, "project": {"name": project, "description": f"Documentation for {project}."}, "pages": ["index.md"]}
    readme = """# Maintaining these docs

Canonical content is Markdown with YAML frontmatter. Edit `index.md` and the pages explicitly listed in `docs.yaml`. The generator never discovers application files or writes project documentation on its own. Add only reviewed, non-sensitive content.

## Build

Use Python 3.10 or later and an environment containing the dependencies in `_tooling/requirements.txt`. Run from the repository root:

```sh
python3 -m pip install -r docs/_tooling/requirements.txt
python3 docs/_tooling/docs.py validate --repo .
python3 docs/_tooling/docs.py build --repo .
python3 docs/_tooling/docs.py build --repo . --strict --check
```

Open `docs/site/index.html` in a browser. The entire `site/` directory is standalone and may be hosted at any path. Publishing it requires your normal release process. Search uses a local script and works without a server. Reading and navigation work without JavaScript; use the native Browse documentation control to collapse or expand the navigation.

## Authoring contract

Every listed page needs `id`, `title`, `type`, `summary`, `audience`, `status`, `sources`, and `related` in YAML frontmatter. Start with the matching page template in `docs/_tooling/templates/` and replace its authoring markers. Use a stable lowercase hyphenated ID. `type` is `tutorial`, `how-to`, `reference`, `explanation`, or `index`. Place each non-index page in the corresponding `tutorials/`, `how-to/`, `reference/`, or `explanation/` directory. The landing page is `index.md`. Create categories only when a real reader need justifies a page. Include one level-1 heading in every page body and register new pages in `docs.yaml`.

Use status `draft`, `needs-review`, or `verified`. Verify factual claims against repository evidence before choosing `verified`. `sources` lists existing repository-relative file paths; checking existence does not prove factual accuracy. `related` lists existing page IDs. JSON schemas are in `_tooling/schemas/`.

Use relative links between listed Markdown pages, including heading fragments. Put explicitly referenced raster images or PDF, TXT, and CSV downloads in `media/`. The build copies those assets. Use explicit HTTPS URLs for other external destinations. Raw HTML is rendered as text. SVG, remote images, root-relative links, symbolic links, and arbitrary repository file downloads are not supported by this starter.

`validate` checks source metadata and local links, including empty links and heading fragments. `build` produces HTML and matching JSON/YAML exports. `build --check` compares expected generated bytes without writing. `--strict` turns authoring warnings into errors: draft or needs-review status, missing evidence on verified non-index pages, unresolved markers in metadata or prose, missing or multiple level-1 headings, and unlisted Markdown files in category directories. Marker diagnostics include the matched text and source line when available; fenced, indented, and inline code examples are excluded. External URL availability and factual accuracy require separate review.

`manifest.json` and `manifest.yaml` are equivalent indexes. `content.json` and `content.yaml` contain the same records with the complete Markdown body. Every page footer links to its Markdown source, both manifests, and both full-content exports. Stable IDs, source paths, headings, and SHA-256 hashes support agent navigation and change detection. Generated files must not be edited by hand. `.diataxis-generated.json` records ownership and hashes so subsequent builds preserve unrelated files and refuse to overwrite manual changes.

Builds assume one writer in a trusted local directory. They preflight all writes, use atomic file replacements, remove only unchanged obsolete generated files, and prune resulting empty directories inside `site/`. A process interruption can leave mixed old/new output; preserve any manual changes before recovering from the recorded hashes.
"""
    temp = Path(tempfile.mkdtemp(prefix=".diataxis-init-", dir=repo))
    try:
        (temp / "docs.yaml").write_bytes(yaml_bytes(config))
        (temp / "index.md").write_text(index, encoding="utf-8")
        (temp / "README.md").write_text(readme, encoding="utf-8")
        tooling = temp / "_tooling"
        (tooling / "site").mkdir(parents=True)
        (tooling / "schemas").mkdir()
        (tooling / "templates").mkdir()
        shutil.copyfile(Path(__file__).resolve(), tooling / "docs.py")
        shutil.copyfile(asset_root / "requirements.txt", tooling / "requirements.txt")
        for path in paths[1:]:
            shutil.copyfile(path, tooling / "site" / path.name)
        for path in schemas:
            shutil.copyfile(path, tooling / "schemas" / path.name)
        for path in templates:
            shutil.copyfile(path, tooling / "templates" / path.name)
        if docs.exists() or docs.is_symlink():
            raise DocsError("docs/ appeared during initialization; refusing to replace it")
        temp.rename(docs)
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    initialize = sub.add_parser("init", help="Create a draft scaffold in a new docs/ directory")
    initialize.add_argument("--repo", required=True)
    initialize.add_argument("--project", required=True)
    for command in ("build", "validate"):
        child = sub.add_parser(command, help="Build exports and site" if command == "build" else "Validate canonical sources without writing")
        child.add_argument("--repo", required=True)
        child.add_argument("--strict", action="store_true", help="Treat draft status and authoring warnings as errors")
        if command == "build":
            child.add_argument("--check", action="store_true", help="Check generated files without writing")
    args = cli.parse_args(argv)
    try:
        repo, docs = get_roots(args.repo)
        if args.command == "init":
            init_docs(repo, docs, args.project)
            print(f"Created a draft documentation scaffold: {docs}")
            return 0
        model = load_model(repo, docs, args.strict)
        outputs = make_outputs(model)
        for warning in model["warnings"]:
            print("Warning: " + warning, file=sys.stderr)
        if args.command == "build":
            materialize(docs, outputs, args.check)
            verb = "Checked" if args.check else "Built"
            print(f"{verb} {len(model['pages'])} pages and {len(outputs)} generated files.")
        else:
            print(f"Validated {len(model['pages'])} canonical pages. Generated files were not compared; use build --check.")
        return 0
    except (DocsError, OSError, UnicodeError, ValueError) as exc:
        print("Error: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
