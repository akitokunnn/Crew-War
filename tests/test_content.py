"""Checks on the skill files themselves: valid frontmatter, working links, no personal data.

A private word list can be added without committing it: put one term per line in a file and point
AWR_DENYLIST at it, e.g. `AWR_DENYLIST=~/my-denylist.txt python -m unittest discover -s tests`.
"""

from __future__ import annotations

import os
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
TEXT_SUFFIXES = {".md", ".py", ".sh", ".svg", ".yml", ".yaml", ".txt", ".html"}
SKIP_DIRS = {".git", "__pycache__", "node_modules"}


def repo_files():
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix in TEXT_SUFFIXES and not SKIP_DIRS & set(path.parts):
            yield path


def frontmatter(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


class TestSkills(unittest.TestCase):
    def test_each_skill_has_valid_frontmatter(self):
        skills = [d for d in SKILLS.iterdir() if d.is_dir()]
        self.assertEqual(sorted(d.name for d in skills), ["crew-mission", "dispatch", "war-room"])
        for d in skills:
            with self.subTest(skill=d.name):
                fm = frontmatter((d / "SKILL.md").read_text(encoding="utf-8"))
                self.assertEqual(fm.get("name"), d.name)
                self.assertRegex(fm["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertTrue(0 < len(fm.get("description", "")) <= 1024)

    def test_relative_links_resolve(self):
        link = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)|(?:src|srcset|href)=\"([^\"#]+)\"")
        for path in ROOT.rglob("*.md"):
            if SKIP_DIRS & set(path.parts):
                continue
            for m in link.finditer(path.read_text(encoding="utf-8")):
                target = m.group(1) or m.group(2)
                if re.match(r"^[a-z]+:", target) or target.startswith("<"):
                    continue
                with self.subTest(file=str(path.relative_to(ROOT)), link=target):
                    self.assertTrue((path.parent / target).exists())

    def test_war_room_points_to_dispatch_instead_of_repeating_it(self):
        text = (SKILLS / "war-room" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("dispatch", text)
        self.assertNotIn("run_codex.py", text)

    def test_crew_mission_points_to_the_other_skills_instead_of_repeating_them(self):
        text = (SKILLS / "crew-mission" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("dispatch", text)
        self.assertIn("war-room", text)
        self.assertNotIn("run_codex.py", text)
        self.assertNotIn("watchdog.sh", text)

    def test_executor_briefs_get_the_working_principles(self):
        ref = SKILLS / "dispatch" / "references" / "working-principles.md"
        self.assertIn("andrej-karpathy-skills", ref.read_text(encoding="utf-8"))
        self.assertIn("working-principles.md", (SKILLS / "dispatch" / "SKILL.md").read_text(encoding="utf-8"))

    def test_alignment_does_not_prescribe_one_question_at_a_time(self):
        files = list(SKILLS.rglob("*.md")) + [ROOT / "README.md", ROOT / "README.zh-CN.md"]
        for path in files:
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("one question at a time", text)
                self.assertNotIn("一次问一个", text)

    def test_work_is_handed_over_unmerged_and_wrapped_up_after_approval(self):
        mission = (SKILLS / "crew-mission" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Do not merge before handing over", mission)
        self.assertIn("Only the user closes a mission", mission)
        self.assertIn("Wrap up once the user approves", mission)
        war_room = (SKILLS / "war-room" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Only the user closes a war room", war_room)
        for path in [*SKILLS.rglob("*.md"), ROOT / "README.md"]:
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("does not hold up the merge", text)
                self.assertNotIn("Only pushing", text)

    def test_war_briefs_start_with_the_war_line(self):
        war_room = (SKILLS / "war-room" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`War: <id> <name>`", war_room)
        self.assertIn("`<YYYYMMDD>-<HHMM>-<slug>`", war_room)
        self.assertIn("war.md", (SKILLS / "war-room" / "references" / "documents.md").read_text(encoding="utf-8"))
        for path in (SKILLS / "dispatch" / "SKILL.md", SKILLS / "dispatch" / "references" / "templates.md"):
            with self.subTest(file=path.name):
                self.assertIn("`War: <id> <name>`", path.read_text(encoding="utf-8"))
        self.assertNotIn("War:", (SKILLS / "crew-mission" / "SKILL.md").read_text(encoding="utf-8"))

    def test_dispatch_settings_name_models_for_real_ai_runs(self):
        text = (SKILLS / "dispatch" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("**Real-AI runs**", text)
        self.assertIn("Real-AI runs item in the settings file", text)

    def test_every_executor_has_a_reference_and_a_launcher(self):
        for name, ref in (("codex", "codex"), ("gemini", "gemini"), ("claude", "claude-code")):
            with self.subTest(executor=name):
                self.assertTrue((SKILLS / "dispatch" / "scripts" / f"run_{name}.py").exists())
                self.assertTrue((SKILLS / "dispatch" / "references" / f"{ref}.md").exists())

    def test_svg_files_are_well_formed(self):
        for path in ROOT.rglob("*.svg"):
            with self.subTest(svg=path.name):
                ET.parse(path)


class TestNoPersonalData(unittest.TestCase):
    PATTERNS = {
        "absolute Windows user path": re.compile(r"[A-Za-z]:\\\\?Users\\\\?(?!<)[A-Za-z0-9._-]+", re.I),
        "absolute macOS user path": re.compile(r"/Users/(?!<)[a-z0-9._-]+/", re.I),
        "absolute Linux home path": re.compile(r"/home/(?!<|runner/)[a-z0-9._-]+/", re.I),
        "email address": re.compile(r"[A-Za-z0-9._%+-]+@(?!example\.)[A-Za-z0-9.-]+\.[a-z]{2,}\b"),
        "secret-looking key": re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,})"),
    }

    def denylist(self):
        path = os.environ.get("AWR_DENYLIST")
        if not path:
            return []
        lines = Path(os.path.expanduser(path)).read_text(encoding="utf-8").splitlines()
        return [w.strip() for w in lines if w.strip() and not w.startswith("#")]

    def test_no_personal_paths_emails_or_secrets(self):
        for path in repo_files():
            text = path.read_text(encoding="utf-8")
            for label, pattern in self.PATTERNS.items():
                with self.subTest(file=str(path.relative_to(ROOT)), check=label):
                    self.assertIsNone(pattern.search(text), pattern.search(text) and pattern.search(text).group(0))

    def test_private_denylist(self):
        words = self.denylist()
        if not words:
            self.skipTest("AWR_DENYLIST not set")
        pattern = re.compile("|".join(rf"\b{re.escape(w)}\b" for w in words), re.I)
        for path in repo_files():
            hits = sorted({m.group(0) for m in pattern.finditer(path.read_text(encoding="utf-8"))})
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
