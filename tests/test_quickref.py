"""Check quickref structure, links, and entry Python snippets."""

import json
import re
from pathlib import Path

import numpy as np
import pytest

DOCS = Path(__file__).resolve().parents[1] / "docs"
QUICKREF = DOCS / "quickref"
LLMS_TXT = DOCS / "llms.txt"

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
TOCTREE = re.compile(r"```\{toctree\}\n(.*?)```", re.DOTALL)
MD_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
BULLET_LINK = re.compile(r"^- \[[^\]]+\]\(([^)]+)\):\s*(.+)$")
HEADING = re.compile(r" {0,3}(#{1,6})\s+(.*)")
MYST_TARGET = re.compile(r"^\(([A-Za-z0-9_-]+)\)=$")
LLMS_BULLET = re.compile(
    r"^- \[[^\]]+\]\(_sources/quickref/([^)]+)\):\s*(.+)$"
)


def iter_python_blocks(path):
    fence = None
    code = None
    start = 0
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        marker = FENCE.fullmatch(line)
        if fence is not None:
            if (
                marker
                and marker[1].startswith(fence)
                and not marker[2].strip()
            ):
                if code is not None:
                    yield start, "\n".join(code)
                fence = None
            elif code is not None:
                code.append(line)
            continue

        if marker:
            fence = marker[1]
            info = marker[2].strip()
            if info == "python":
                code = []
            elif info == "python quickref-skip":
                code = None
            elif info.startswith("python"):
                raise ValueError(
                    f"{path}:{line_number}: unknown python fence tag {info!r}"
                    ", use 'python' or 'python quickref-skip'"
                )
            else:
                code = None
            start = line_number + 1

    if fence is not None:
        raise ValueError(f"{path}:{start - 1}: unclosed code fence")


def _slugify(heading):
    # match myst/github heading slug generation
    text = re.sub(r"[`*_~]", "", heading.strip()).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s+", "-", text).strip("-")


def _iter_non_code_lines(lines):
    fence = None
    for line in lines:
        marker = FENCE.fullmatch(line)
        if fence is not None:
            if (
                marker
                and marker[1].startswith(fence)
                and not marker[2].strip()
            ):
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        yield line


def _extract_anchors(path):
    if path.suffix == ".ipynb":
        nb = json.loads(path.read_text(encoding="utf-8"))
        lines = [
            line
            for cell in nb.get("cells", [])
            if cell.get("cell_type") == "markdown"
            for line in "".join(cell.get("source", [])).splitlines()
        ]
    else:
        lines = path.read_text(encoding="utf-8").splitlines()

    anchors = set()
    for line in _iter_non_code_lines(lines):
        target_match = MYST_TARGET.match(line.strip())
        if target_match:
            anchors.add(target_match.group(1))
            continue

        heading_match = HEADING.match(line)
        if heading_match:
            anchors.add(_slugify(heading_match.group(2)))

    return anchors


def _quickref_dirs():
    dirs = [QUICKREF]
    for path in sorted(QUICKREF.rglob("*")):
        if path.is_dir() and any(path.rglob("*.md")):
            dirs.append(path)
    return dirs


def _is_orphan(path):
    # redirect pages use `orphan: true` front matter to stay out of toctrees
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return False
    for line in lines[1:]:
        stripped = line.strip()
        if stripped == "---":
            return False
        if stripped == "orphan: true":
            return True
    return False


def _immediate_children(directory):
    entries = sorted(
        p.name
        for p in directory.glob("*.md")
        if p.name != "index.md" and not _is_orphan(p)
    )
    subdirs = sorted(
        f"{p.name}/index.md"
        for p in directory.iterdir()
        if p.is_dir() and any(p.rglob("*.md"))
    )
    return entries + subdirs


def _parse_bullet_summaries(text):
    bullets = {}
    for line in text.splitlines():
        match = BULLET_LINK.match(line.strip())
        if match:
            bullets[match.group(1)] = match.group(2).strip()
    return bullets


SNIPPET_ENTRIES = []
for path in sorted(QUICKREF.rglob("*.md")):
    if path.name == "index.md":
        continue
    blocks = list(iter_python_blocks(path))
    if blocks:
        entry = path.relative_to(QUICKREF).as_posix()
        SNIPPET_ENTRIES.append(pytest.param(path, blocks, id=entry))
if not SNIPPET_ENTRIES:
    raise ValueError(f"No runnable quickref snippets in {QUICKREF}")


@pytest.mark.parametrize(("path", "blocks"), SNIPPET_ENTRIES)
def test_quickref_snippets(path, blocks, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    namespace = {"__name__": "__main__"}
    for line_number, code in blocks:
        exec(  # noqa: S102
            compile("\n" * (line_number - 1) + code, str(path), "exec"),
            namespace,
        )


class TestQuickrefStructure:
    @pytest.mark.parametrize(
        "directory",
        _quickref_dirs(),
        ids=lambda d: d.relative_to(DOCS).as_posix(),
    )
    def test_directory_index_matches_children(self, directory):
        index = directory / "index.md"
        assert index.exists(), f"missing {index}"
        text = index.read_text(encoding="utf-8")

        expected_links = set(_immediate_children(directory))
        expected_toctree = {
            link.removesuffix(".md") for link in expected_links
        }

        toctree_entries = set()
        for match in TOCTREE.finditer(text):
            for raw in match.group(1).splitlines():
                item = raw.strip()
                if item and not item.startswith(":"):
                    toctree_entries.add(item)
        assert toctree_entries == expected_toctree

        bullet_links = _parse_bullet_summaries(text)
        assert set(bullet_links) == expected_links
        for target, summary in bullet_links.items():
            assert summary, f"{index}: missing one-line summary for {target}"

    def test_entries_have_one_h1(self):
        for path in sorted(QUICKREF.rglob("*.md")):
            if path.name == "index.md" or _is_orphan(path):
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            h1s = [
                m.group(2)
                for line in _iter_non_code_lines(lines)
                if (m := HEADING.match(line)) and m.group(1) == "#"
            ]
            assert len(h1s) == 1, f"{path}: expected 1 H1, got {len(h1s)}"

    def test_orphan_redirects_point_to_current_entries(self):
        for path in sorted(QUICKREF.rglob("*.md")):
            if not _is_orphan(path):
                continue
            text = path.read_text(encoding="utf-8")
            targets = [
                (path.parent / target.split("#", 1)[0]).resolve()
                for target in MD_LINK.findall(text)
                if not target.startswith(("http://", "https://", "#"))
            ]
            assert any(
                t.exists() and t.suffix == ".md" and not _is_orphan(t)
                for t in targets
            ), f"{path}: orphan redirect must link to a current entry"

    def test_llms_txt_lists_top_level_indexes(self):
        text = LLMS_TXT.read_text(encoding="utf-8")
        llms_bullets = {}
        for line in text.splitlines():
            match = LLMS_BULLET.match(line.strip())
            if match:
                llms_bullets[match.group(1)] = match.group(2).strip()

        expected = {"index.md"} | set(_immediate_children(QUICKREF))
        assert set(llms_bullets) == expected

        # topic summaries in llms.txt should match quickref/index.md
        index_bullets = _parse_bullet_summaries(
            (QUICKREF / "index.md").read_text(encoding="utf-8")
        )
        for topic, summary in index_bullets.items():
            assert llms_bullets[topic] == summary

    def test_relative_links_exist(self):
        anchor_cache = {}
        for path in sorted(QUICKREF.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for target in MD_LINK.findall(text):
                if target.startswith(("http://", "https://", "#")):
                    continue
                file_part, *frag = target.split("#", 1)
                resolved = (path.parent / file_part).resolve()
                assert resolved.exists(), (
                    f"{path}: broken relative link {target!r}"
                )
                if frag:
                    if resolved not in anchor_cache:
                        anchor_cache[resolved] = _extract_anchors(resolved)
                    assert frag[0] in anchor_cache[resolved], (
                        f"{path}: broken anchor #{frag[0]} in {target!r}"
                    )


def test_cups_in_3d_snippet_joins_projected_endpoints():
    path = QUICKREF / "lines" / "cups-in-3d.md"
    blocks = list(iter_python_blocks(path))
    namespace = {"__name__": "__main__"}
    for line_number, code in blocks:
        exec(  # noqa: S102
            compile("\n" * (line_number - 1) + code, str(path), "exec"),
            namespace,
        )

    d = namespace["d"]
    (arc,) = d.ax.patches
    verts = d.ax.transData.inverted().transform(
        arc.get_transform().transform(arc.get_path().vertices)
    )
    a = np.array(namespace["a"])
    b = np.array(namespace["b"])
    assert verts[0] == pytest.approx(b, abs=1e-9)
    assert verts[-1] == pytest.approx(a, abs=1e-9)
    chord = b - a
    diam = np.linalg.norm(chord)
    left = np.array([-chord[1], chord[0]]) / diam
    depth = (verts - a) @ left
    assert depth.max() == pytest.approx(diam / 2, rel=1e-3)
