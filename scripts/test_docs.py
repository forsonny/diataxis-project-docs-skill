#!/usr/bin/env python3
"""Exercise the documentation generator with isolated local repositories.

Install scripts/requirements-test.txt, then run from the package root:
    python3 -m unittest discover -s scripts -p 'test_*.py' -v

These tests do not fetch links, run documented commands, or publish anything.
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from html.parser import HTMLParser
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import jsonschema
import yaml


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("diataxis_docs_under_test", PACKAGE_ROOT / "scripts/docs.py")
docs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(docs)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.append(dict(attrs).get("href"))


class DocsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="diataxis-test-")
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / "repo"
        self.repo.mkdir()
        self.docs = self.repo / "docs"
        (self.repo / "evidence.txt").write_text("Synthetic repository evidence.\n", encoding="utf-8")
        docs.init_docs(self.repo, self.docs, "Fixture")
        self.write_page("index.md", "# Fixture\n\nReviewed fixture documentation.\n")

    def config(self):
        return yaml.safe_load((self.docs / "docs.yaml").read_text(encoding="utf-8"))

    def write_config(self, value):
        (self.docs / "docs.yaml").write_text(yaml.safe_dump(value, sort_keys=False), encoding="utf-8")

    def write_page(self, name, body, *, newline="\n", register=True, **changes):
        kind = "index" if name == "index.md" else {
            "tutorials": "tutorial", "how-to": "how-to",
            "reference": "reference", "explanation": "explanation",
        }[Path(name).parts[0]]
        metadata = {
            "id": "home" if kind == "index" else Path(name).stem,
            "title": "Fixture" if kind == "index" else Path(name).stem.title(),
            "type": kind,
            "summary": "A reviewed fixture page.",
            "audience": ["maintainers"],
            "status": "verified",
            "sources": ["evidence.txt"],
            "related": [],
        }
        metadata.update(changes)
        text = "---\n" + yaml.safe_dump(metadata, sort_keys=False) + "---\n\n" + body
        raw = text.replace("\n", newline).encode("utf-8")
        destination = self.docs / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        config = self.config()
        if register and name not in config["pages"]:
            config["pages"].append(name)
            self.write_config(config)
        return metadata, raw

    def remove_page(self, name):
        config = self.config()
        config["pages"].remove(name)
        self.write_config(config)
        (self.docs / name).unlink()

    def model(self, strict=True):
        return docs.load_model(self.repo, self.docs, strict)

    def build(self, check=False):
        outputs = docs.make_outputs(self.model())
        docs.materialize(self.docs, outputs, check)
        return outputs

    def cli(self, *arguments):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = docs.main([*arguments, "--repo", str(self.repo)])
        return code, stdout.getvalue(), stderr.getvalue()

    def snapshot(self):
        return {
            str(path.relative_to(self.docs)): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.docs.rglob("*") if path.is_file() and not path.is_symlink()
        }

    def assert_warning(self, pattern):
        self.assertRegex("\n".join(self.model(strict=False)["warnings"]), pattern)
        with self.assertRaisesRegex(docs.DocsError, "Strict validation failed"):
            self.model(strict=True)

    def schema(self, name):
        return json.loads((PACKAGE_ROOT / "assets/schemas" / (name + ".schema.json")).read_text(encoding="utf-8"))

    def search_records(self, outputs):
        script = outputs["site/assets/search-data.js"].decode("utf-8")
        return json.loads(script.removeprefix("window.DIATAXIS_SEARCH = ").removesuffix(";\n"))

    def test_init_bundles_resources_and_refuses_existing_docs(self):
        tooling = self.docs / "_tooling"
        expected = {"docs.py", "requirements.txt", "site/style.css", "site/app.js"}
        expected.update("schemas/" + path.name for path in (PACKAGE_ROOT / "assets/schemas").glob("*.json"))
        expected.update("templates/" + path.name for path in (PACKAGE_ROOT / "assets/templates").glob("*.md"))
        self.assertEqual(5, len(list((tooling / "templates").glob("*.md"))))
        self.assertTrue(all((tooling / name).is_file() for name in expected))
        self.assertFalse((tooling / "test_docs.py").exists())
        readme = (self.docs / "README.md").read_text(encoding="utf-8")
        self.assertIn("_tooling/templates/", readme)
        self.assertIn("python3 docs/_tooling/docs.py", readme)
        self.assertNotIn("\npython ", readme)
        before = self.snapshot()
        with self.assertRaisesRegex(docs.DocsError, "already exists"):
            docs.init_docs(self.repo, self.docs, "Replacement")
        self.assertEqual(before, self.snapshot())

    def test_init_rejects_missing_template_before_creating_docs(self):
        incomplete = Path(self.temp.name) / "incomplete-assets"
        shutil.copytree(PACKAGE_ROOT / "assets", incomplete)
        (incomplete / "templates/tutorial.md").unlink()
        empty_repo = Path(self.temp.name) / "empty-repo"
        empty_repo.mkdir()
        with mock.patch.object(docs, "resources", return_value=incomplete):
            with self.assertRaises(docs.DocsError):
                docs.init_docs(empty_repo, empty_repo / "docs", "Incomplete")
        self.assertFalse((empty_repo / "docs").exists())
        self.assertEqual([], list(empty_repo.iterdir()))

    def test_copied_generator_validates_builds_and_checks_without_skill(self):
        script = self.docs / "_tooling/docs.py"
        for flags in (["validate", "--strict"], ["build", "--strict"], ["build", "--strict", "--check"]):
            with self.subTest(flags=flags):
                completed = subprocess.run(
                    [sys.executable, str(script), *flags, "--repo", str(self.repo)],
                    cwd=self.temp.name, text=True, capture_output=True, check=False,
                )
                self.assertEqual(0, completed.returncode, completed.stderr)

    def test_draft_scaffold_is_not_silently_verified(self):
        empty_repo = Path(self.temp.name) / "draft-repo"
        empty_repo.mkdir()
        docs.init_docs(empty_repo, empty_repo / "docs", "Draft")
        model = docs.load_model(empty_repo, empty_repo / "docs", False)
        self.assertEqual("draft", model["pages"][0]["record"]["status"])
        with self.assertRaisesRegex(docs.DocsError, "status is draft"):
            docs.load_model(empty_repo, empty_repo / "docs", True)

    def test_json_yaml_parity_source_preservation_and_all_schemas(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)):
                body = "# Fixture\n\nFirst line\nsecond line.\n\n```text\nline one\nline two\n```\n"
                metadata, raw = self.write_page("index.md", body, newline=newline)
                outputs = self.build()
                jsonschema.validate(self.config(), self.schema("config"))
                jsonschema.validate(metadata, self.schema("page"))
                for kind in ("manifest", "content"):
                    value = json.loads(outputs[kind + ".json"])
                    self.assertEqual(value, yaml.safe_load(outputs[kind + ".yaml"]))
                    jsonschema.validate(value, self.schema(kind))
                    self.assertEqual(outputs[kind + ".json"], outputs["site/" + kind + ".json"])
                    self.assertEqual(outputs[kind + ".yaml"], outputs["site/" + kind + ".yaml"])
                content = json.loads(outputs["content.json"])["pages"][0]
                self.assertEqual(body.replace("\n", newline), content["body_markdown"])
                self.assertEqual(docs.digest(raw), content["source_sha256"])
                self.assertEqual(raw, outputs["site/source/index.md"])

    def test_related_ids_use_same_schema_pattern_as_page_ids(self):
        metadata, _ = self.write_page("index.md", "# Fixture\n")
        outputs = self.build()
        samples = {
            "page": metadata,
            "manifest": json.loads(outputs["manifest.json"]),
            "content": json.loads(outputs["content.json"]),
        }
        for kind, sample in samples.items():
            with self.subTest(schema=kind):
                invalid = deepcopy(sample)
                record = invalid if kind == "page" else invalid["pages"][0]
                record["related"] = ["Invalid ID"]
                with self.assertRaises(jsonschema.ValidationError):
                    jsonschema.validate(invalid, self.schema(kind))

    def test_check_is_read_only_and_detects_stale_and_missing_outputs(self):
        self.build()
        before = self.snapshot()
        self.assertEqual(0, self.cli("build", "--strict", "--check")[0])
        self.assertEqual(before, self.snapshot())
        self.write_page("index.md", "# Fixture\n\nChanged canonical source.\n")
        before = self.snapshot()
        code, _, error = self.cli("build", "--strict", "--check")
        self.assertEqual(1, code)
        self.assertIn("stale or missing", error)
        self.assertEqual(before, self.snapshot())
        self.build()
        (self.docs / "site/index.html").unlink()
        before = self.snapshot()
        self.assertEqual(1, self.cli("build", "--strict", "--check")[0])
        self.assertEqual(before, self.snapshot())

    def test_repeated_build_is_deterministic(self):
        first = self.build()
        second = self.build()
        self.assertEqual(first, second)
        self.assertEqual(first, docs.make_outputs(self.model()))

    def test_unowned_collision_preflights_all_outputs(self):
        collision = self.docs / "site/source/index.md"
        collision.parent.mkdir(parents=True)
        collision.write_bytes(b"Handwritten source download.\n")
        before = self.snapshot()
        with self.assertRaisesRegex(docs.DocsError, "unowned file"):
            self.build()
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.docs / "manifest.json").exists())

    def test_manually_edited_output_is_preserved_on_build_and_check(self):
        self.build()
        generated = self.docs / "site/index.html"
        generated.write_bytes(generated.read_bytes() + b"\nManual note.\n")
        before = self.snapshot()
        for command in (("build", "--strict"), ("build", "--strict", "--check")):
            with self.subTest(command=command):
                code, _, error = self.cli(*command)
                self.assertEqual(1, code)
                self.assertIn("edited manually", error)
                self.assertEqual(before, self.snapshot())

    def test_obsolete_pages_are_removed_and_empty_site_directories_pruned(self):
        name = "tutorials/deep/start.md"
        self.write_page(name, "# Start\n\nA reviewed tutorial.\n")
        self.build()
        self.assertTrue((self.docs / "site/tutorials/deep/start.html").is_file())
        self.remove_page(name)
        before = self.snapshot()
        code, _, error = self.cli("build", "--strict", "--check")
        self.assertEqual(1, code)
        self.assertIn("obsolete", error)
        self.assertEqual(before, self.snapshot())
        self.build()
        self.assertFalse((self.docs / "site/tutorials").exists())
        self.assertFalse((self.docs / "site/source/tutorials").exists())
        self.assertTrue((self.docs / "site").is_dir())
        self.assertTrue((self.docs / "site/source/index.md").is_file())
        self.assertTrue((self.docs / "tutorials/deep").is_dir())

    def test_pruning_preserves_unowned_neighbors(self):
        self.write_page("tutorials/start.md", "# Start\n")
        self.build()
        neighbor = self.docs / "site/tutorials/notes.txt"
        neighbor.write_bytes(b"Unowned notes.\n")
        self.remove_page("tutorials/start.md")
        self.build()
        self.assertEqual(b"Unowned notes.\n", neighbor.read_bytes())
        self.assertFalse((self.docs / "site/tutorials/start.html").exists())

    def test_manually_edited_obsolete_page_is_preserved(self):
        self.write_page("tutorials/start.md", "# Start\n")
        self.build()
        output = self.docs / "site/tutorials/start.html"
        output.write_bytes(output.read_bytes() + b"\nHandwritten addition.\n")
        self.remove_page("tutorials/start.md")
        before = self.snapshot()
        with self.assertRaisesRegex(docs.DocsError, "edited manually"):
            self.build()
        self.assertEqual(before, self.snapshot())

    def test_wrapped_inline_text_preserves_word_boundaries(self):
        for source in ("Hello\nworld with *emphasis* and `code`", "Hello  \nworld with *emphasis* and `code`"):
            with self.subTest(source=source):
                token = next(token for token in docs.parser().parse(source) if token.type == "inline")
                self.assertEqual("Hello world with emphasis and code", docs.inline_text(token))

    def test_wrapped_heading_slug_and_search_text(self):
        self.write_page("index.md", "Wrapped\nheading\n=======\n\nHello\nworld.\n\nHard  \nbreak.\n\n[Jump](#wrapped-heading)\n")
        model = self.model()
        self.assertEqual({"level": 1, "text": "Wrapped heading", "id": "wrapped-heading"}, model["pages"][0]["record"]["headings"][0])
        search = self.search_records(docs.make_outputs(model))[0]
        self.assertIn("Hello world.", search["text"])
        self.assertIn("Hard break.", search["text"])
        self.assertEqual(["Wrapped heading"], search["headings"])

    def test_empty_links_fail_validate_and_build(self):
        for link in ("[Broken]()", "[Broken](   )"):
            with self.subTest(link=link):
                self.write_page("index.md", "# Fixture\n\n" + link + "\n")
                for command in ("validate", "build"):
                    code, _, error = self.cli(command)
                    self.assertEqual(1, code)
                    self.assertIn("empty link target", error)
                self.assertFalse((self.docs / "site").exists())

    def test_same_page_anchor_and_relative_page_links_work(self):
        self.write_page("tutorials/start.md", "# Start\n\n[Home](../index.md#fixture)\n", related=["home"])
        self.write_page("index.md", "# Fixture\n\n## Section\n\n[Jump](#section) and [Start](tutorials/start.md#start).\n", related=["start"])
        outputs = self.build()
        self.assertIn(b'href="#section"', outputs["site/index.html"])
        self.assertIn(b'href="tutorials/start.html#start"', outputs["site/index.html"])
        self.assertIn(b'href="../index.html#fixture"', outputs["site/tutorials/start.html"])

    def test_prose_placeholders_report_token_and_source_line(self):
        _, raw = self.write_page("index.md", "# Fixture\n\nReplace {{name}} here.\n\nTODO finish this paragraph.\n")
        warnings = self.model(strict=False)["warnings"]
        for token in ("{{name}}", "TODO"):
            line = next(i for i, text in enumerate(raw.decode("utf-8").splitlines(), 1) if token in text)
            matches = [warning for warning in warnings if token in warning]
            self.assertTrue(matches, warnings)
            self.assertTrue(any("index.md" in item and f"line {line}" in item for item in matches), matches)
        with self.assertRaisesRegex(docs.DocsError, "Strict validation failed"):
            self.model()

    def test_frontmatter_placeholders_report_token_and_source_line(self):
        _, raw = self.write_page("index.md", "# Fixture\n", summary="TBD summary with {{value}}")
        line = next(i for i, text in enumerate(raw.decode("utf-8").splitlines(), 1) if "TBD" in text)
        warnings = self.model(strict=False)["warnings"]
        for token in ("TBD", "{{value}}"):
            self.assertTrue(any(token in warning and f"line {line}" in warning for warning in warnings), warnings)
        with self.assertRaisesRegex(docs.DocsError, "Strict validation failed"):
            self.model()

    def test_crlf_prose_placeholder_keeps_original_source_line(self):
        _, raw = self.write_page(
            "index.md", "# Fixture\n\nA wrapped paragraph\nTODO complete this line.\n", newline="\r\n",
        )
        line = next(i for i, text in enumerate(raw.decode("utf-8").splitlines(), 1) if "TODO" in text)
        warnings = self.model(strict=False)["warnings"]
        self.assertEqual(1, len(warnings), warnings)
        self.assertIn("TODO", warnings[0])
        self.assertIn(f"line {line}", warnings[0])

    def test_placeholder_after_multiline_inline_code_has_correct_line(self):
        _, raw = self.write_page(
            "index.md", "# Fixture\n\nExample `ignored\n{{literal}}` then {{actual}}.\n",
        )
        line = next(i for i, text in enumerate(raw.decode("utf-8").splitlines(), 1) if "{{actual}}" in text)
        warnings = self.model(strict=False)["warnings"]
        self.assertEqual(1, len(warnings), warnings)
        self.assertIn("{{actual}}", warnings[0])
        self.assertIn(f"line {line}", warnings[0])

    def test_table_code_is_excluded_and_prose_placeholder_is_located(self):
        _, raw = self.write_page(
            "index.md", "# Fixture\n\n| Syntax | Meaning |\n| --- | --- |\n"
            "| `{{name}}` | TODO document this value. |\n| `FIXME` | An example literal. |\n",
        )
        line = next(i for i, text in enumerate(raw.decode("utf-8").splitlines(), 1) if "TODO" in text)
        warnings = self.model(strict=False)["warnings"]
        self.assertEqual(1, len(warnings), warnings)
        self.assertIn("TODO", warnings[0])
        self.assertIn(f"line {line}", warnings[0])

    def test_repeated_placeholder_in_inline_code_and_prose_warns_once(self):
        self.write_page("index.md", "# Fixture\n\n`TODO` is the marker. TODO finish this paragraph.\n")
        warnings = self.model(strict=False)["warnings"]
        self.assertEqual(1, len(warnings), warnings)
        self.assertIn("TODO", warnings[0])

    def test_multiline_frontmatter_reports_the_matching_value_line(self):
        self.write_page("index.md", "# Fixture\n")
        page = self.docs / "index.md"
        text = page.read_text(encoding="utf-8").replace(
            "summary: A reviewed fixture page.", "summary: |\n  A first line.\n  TBD explanation.",
        )
        page.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
        line = next(i for i, value in enumerate(text.splitlines(), 1) if "TBD" in value)
        warnings = self.model(strict=False)["warnings"]
        self.assertEqual(1, len(warnings), warnings)
        self.assertIn("TBD", warnings[0])
        self.assertIn(f"line {line}", warnings[0])

    def test_code_examples_do_not_trigger_placeholder_warnings(self):
        body = (
            "# Fixture\n\nInline examples: `TODO` and ``{{ value }}``.\n\n"
            "```jinja\n{{ fenced }}\nFIXME\n${{ github.actor }}\n```\n\n"
            "~~~text\nTBD\n~~~\n\n"
            "    {{ indented }}\n    TODO\n\n"
            "> ```text\n> {{ quoted_fence }}\n> FIXME\n> ```\n"
        )
        self.write_page("index.md", body)
        self.assertEqual([], self.model()["warnings"])
        self.assertEqual(0, self.cli("build", "--strict")[0])

    def test_yaml_comments_are_not_authoring_values(self):
        page = self.docs / "index.md"
        page.write_text(page.read_text(encoding="utf-8").replace("title: Fixture", "title: Fixture # TODO is an example comment"), encoding="utf-8")
        self.assertEqual([], self.model()["warnings"])

    def test_project_placeholder_reports_matching_token(self):
        config = self.config()
        config["project"]["description"] = "Replace {{project}}."
        self.write_config(config)
        self.assert_warning(r"\{\{project\}\}")

    def test_merged_project_placeholders_report_source_line_and_fail_strict(self):
        cases = (
            (
                "merged configuration", "TODO",
                '<<:\n  schema_version: "1.0"\n  project:\n'
                '    name: "TODO"\n    description: "Project documentation"\n'
                '  pages:\n    - index.md\n',
            ),
            (
                "nested project merge", "{{project}}",
                'schema_version: "1.0"\nproject:\n  name: "Fixture"\n'
                '  <<:\n    description: "Replace {{project}}."\n'
                'pages:\n  - index.md\n',
            ),
        )
        for label, token, text in cases:
            with self.subTest(case=label):
                (self.docs / "docs.yaml").write_text(text, encoding="utf-8")
                line = next(i for i, value in enumerate(text.splitlines(), 1) if token in value)
                expected = f"docs/docs.yaml: line {line}: unresolved authoring placeholder {token!r}"
                self.assertEqual([expected], self.model(strict=False)["warnings"])
                with self.assertRaisesRegex(docs.DocsError, "Strict validation failed") as error:
                    self.model()
                self.assertIn(expected, str(error.exception))

    def test_missing_and_multiple_h1_headings_warn_and_fail_strict(self):
        for body, pattern in (("## Section\n\nText.\n", "no level-1"), ("# One\n\n# Two\n", "multiple level-1")):
            with self.subTest(body=body):
                self.write_page("index.md", body)
                self.assert_warning(pattern)

    def test_unlisted_category_pages_warn_but_root_readme_does_not(self):
        self.assertEqual([], self.model()["warnings"])
        self.write_page("how-to/nested/unlisted.md", "# Unlisted\n", register=False)
        self.assert_warning(r"how-to/nested/unlisted\.md: Markdown file is not listed in docs/docs\.yaml")

    def test_unlisted_scan_skips_symlink_files_and_directories(self):
        outside = Path(self.temp.name) / "unlisted-outside"
        outside.mkdir()
        (outside / "ignored.md").write_text("# External file\n", encoding="utf-8")
        (self.docs / "tutorials").symlink_to(outside, target_is_directory=True)
        (self.docs / "reference").mkdir()
        (self.docs / "reference/nested").symlink_to(outside, target_is_directory=True)
        (self.docs / "explanation").mkdir()
        (self.docs / "explanation/ignored.md").symlink_to(outside / "ignored.md")
        self.assertEqual([], self.model()["warnings"])

    def test_manifest_and_content_download_links_work_at_each_depth(self):
        self.write_page("reference/deep/options.md", "# Options\n")
        outputs = self.build()
        for page, prefix in (("site/index.html", ""), ("site/reference/deep/options.html", "../../")):
            with self.subTest(page=page):
                parsed = Links()
                parsed.feed(outputs[page].decode("utf-8"))
                for name in ("manifest.json", "manifest.yaml", "content.json", "content.yaml"):
                    self.assertIn(prefix + name, parsed.hrefs)

    def test_symlinked_docs_root_is_rejected(self):
        alias = Path(self.temp.name) / "alias-repo"
        alias.mkdir()
        (alias / "docs").symlink_to(self.docs, target_is_directory=True)
        with self.assertRaisesRegex(docs.DocsError, "symbolic link"):
            docs.get_roots(str(alias))

    def test_symlinked_page_and_evidence_are_rejected(self):
        evidence = self.repo / "evidence.txt"
        (self.repo / "linked-evidence.txt").symlink_to(evidence)
        self.write_page("index.md", "# Fixture\n", sources=["linked-evidence.txt"])
        with self.assertRaisesRegex(docs.DocsError, "symbolic links"):
            self.model()
        self.write_page("index.md", "# Fixture\n")
        original = self.docs / "index.md"
        target = self.repo / "original-page.md"
        original.rename(target)
        original.symlink_to(target)
        with self.assertRaisesRegex(docs.DocsError, "symbolic links"):
            self.model()

    def test_symlinked_media_is_rejected(self):
        (self.docs / "media").mkdir()
        external = Path(self.temp.name) / "image.png"
        external.write_bytes(b"fixture image bytes")
        (self.docs / "media/image.png").symlink_to(external)
        self.write_page("index.md", "# Fixture\n\n![Image](media/image.png)\n")
        with self.assertRaisesRegex(docs.DocsError, "symbolic links"):
            self.model()

    def test_symlinked_output_directory_is_rejected_without_writes(self):
        outside = Path(self.temp.name) / "outside-output"
        outside.mkdir()
        (self.docs / "site").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(docs.DocsError, "symbolic links"):
            self.build()
        self.assertEqual([], list(outside.iterdir()))
        self.assertFalse((self.docs / "manifest.json").exists())

    def test_symlinked_output_file_is_rejected_without_writes(self):
        outside = Path(self.temp.name) / "external-manifest.json"
        outside.write_bytes(b"external fixture")
        (self.docs / "manifest.json").symlink_to(outside)
        with self.assertRaisesRegex(docs.DocsError, "symbolic links"):
            self.build()
        self.assertEqual(b"external fixture", outside.read_bytes())

    def test_paths_cannot_escape_their_roots(self):
        for value in ("../outside.md", "/absolute.md", "folder/../page.md", "folder//page.md", "folder\\page.md"):
            with self.subTest(value=value):
                with self.assertRaises(docs.DocsError):
                    docs.contained_path(self.docs, value, "fixture")
        self.write_page("index.md", "# Fixture\n", sources=["../outside.txt"])
        with self.assertRaises(docs.DocsError):
            self.model()

    def test_links_cannot_escape_docs(self):
        for destination in ("../evidence.txt", "%2e%2e/evidence.txt", "/index.md"):
            with self.subTest(destination=destination):
                self.write_page("index.md", f"# Fixture\n\n[Outside]({destination})\n")
                with self.assertRaises(docs.DocsError):
                    self.model()

    def test_duplicate_and_nonscalar_yaml_keys_are_rejected(self):
        for text in ("key: one\nkey: two\n", "? [one, two]\n: value\n", "base: &base\n  key: one\nmerged:\n  <<: *base\n  key: two\n"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(docs.DocsError, "invalid YAML"):
                    docs.read_yaml(text, "fixture")
        config = self.docs / "docs.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "pages: [index.md]\n", encoding="utf-8")
        code, _, error = self.cli("validate")
        self.assertEqual(1, code)
        self.assertIn("Duplicate YAML key", error)

    def test_malformed_yaml_and_frontmatter_are_rejected(self):
        for text in ("key: [unclosed\n", "key: *unknown\n"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(docs.DocsError, "invalid YAML"):
                    docs.read_yaml(text, "fixture")
        for text in ("# Missing metadata\n", "---\nid: home\n# Unclosed metadata\n"):
            with self.subTest(text=text):
                (self.docs / "index.md").write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(docs.DocsError, "frontmatter"):
                    self.model()

    def test_remote_images_svg_and_unsupported_schemes_are_rejected(self):
        (self.docs / "media").mkdir()
        (self.docs / "media/example.svg").write_text("<svg/>\n", encoding="utf-8")
        cases = (
            ("![Image](https://example.invalid/image.png)", "local docs/media image"),
            ("![Image](media/example.svg)", "unsupported media extension"),
            ("[Link](javascript:noop)", "unsupported URL scheme"),
            ("[Link](file:///unused)", "unsupported URL scheme"),
            ("[Link](data:text/plain,example)", "unsupported URL scheme"),
        )
        for body, message in cases:
            with self.subTest(body=body):
                self.write_page("index.md", "# Fixture\n\n" + body + "\n")
                with self.assertRaisesRegex(docs.DocsError, message):
                    self.model()

    def test_ownership_record_cannot_name_source_files_or_traversal(self):
        for name in ("index.md", "../outside.txt", "site/../index.md"):
            with self.subTest(name=name):
                record = {"schema_version": docs.VERSION, "files": {name: "0" * 64}}
                (self.docs / docs.OWNER_FILE).write_text(json.dumps(record), encoding="utf-8")
                with self.assertRaises(docs.DocsError):
                    self.build()


if __name__ == "__main__":
    unittest.main()
