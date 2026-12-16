#!/usr/bin/env python3
"""Refresh generated repository and language sections in the profile README."""

from collections import Counter
from datetime import datetime
from html import escape
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


README = Path("README.md")
PROFILE_REPOSITORY = "bijit910"
API_URL = "https://api.github.com/users/bijit910/repos?type=owner&sort=pushed&per_page=100&page={}"
PAGE_SIZE = 100
MARKERS = {
    "projects": ("<!-- AUTO-PROJECTS:START -->", "<!-- AUTO-PROJECTS:END -->"),
    "languages": ("<!-- AUTO-LANGUAGES:START -->", "<!-- AUTO-LANGUAGES:END -->"),
}
LANGUAGE_BADGES = {
    "C": ("555555", "c"),
    "C++": ("00599C", "cplusplus"),
    "C#": ("512BD4", "csharp"),
    "CSS": ("663399", "css3"),
    "Dart": ("0175C2", "dart"),
    "Go": ("00ADD8", "go"),
    "HTML": ("E34F26", "html5"),
    "Java": ("ED8B00", "openjdk"),
    "JavaScript": ("F7DF1E", "javascript"),
    "Jupyter Notebook": ("F37626", "jupyter"),
    "Kotlin": ("7F52FF", "kotlin"),
    "PHP": ("777BB4", "php"),
    "Python": ("3776AB", "python"),
    "Ruby": ("CC342D", "ruby"),
    "Rust": ("DEA584", "rust"),
    "Shell": ("4EAA25", "gnubash"),
    "Swift": ("F05138", "swift"),
    "TypeScript": ("3178C6", "typescript"),
}


def fetch_repositories():
    repositories = []
    page = 1
    while True:
        request = Request(
            API_URL.format(page),
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "bijit910-profile-readme-refresh",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                page_repositories = json.load(response)
        except (HTTPError, URLError, TimeoutError) as error:
            raise RuntimeError(f"GitHub API request failed on page {page}: {error}") from error

        if not isinstance(page_repositories, list):
            raise RuntimeError(f"Unexpected GitHub API response on page {page}")
        repositories.extend(
            repository
            for repository in page_repositories
            if not repository.get("fork")
            and repository.get("name", "").casefold() != PROFILE_REPOSITORY.casefold()
        )
        if len(page_repositories) < PAGE_SIZE:
            return repositories
        page += 1


def markdown_cell(value):
    value = str(value or "").replace("\r", " ").replace("\n", " ").strip()
    value = value.replace("\\", "\\\\").replace("|", "\\|")
    return escape(value, quote=False)


def format_projects(repositories):
    if not repositories:
        return "_No public repositories yet._"

    rows = [
        "| Project | Primary language | Last push (UTC) | Description |",
        "| --- | --- | --- | --- |",
    ]
    for repository in repositories:
        pushed = repository.get("pushed_at")
        if pushed:
            pushed = datetime.fromisoformat(pushed.replace("Z", "+00:00")).strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            )
        else:
            pushed = "n/a"
        name = markdown_cell(repository.get("name", "Repository"))
        url = repository.get("html_url", "")
        language = markdown_cell(repository.get("language") or "—")
        description = markdown_cell(repository.get("description") or "No description yet.")
        rows.append(f"| [**{name}**]({url}) | {language} | {pushed} | {description} |")
    return "\n".join(rows)


def format_languages(repositories):
    counts = Counter(
        repository["language"]
        for repository in repositories
        if repository.get("language")
    )
    languages = sorted(counts, key=lambda language: (-counts[language], language.casefold()))
    if not languages:
        return "_No primary languages detected yet._"

    animated_languages = " · ".join(languages[:8])
    animated_line = quote(f"Primary languages  /  {animated_languages}", safe="")
    typing_url = (
        "https://readme-typing-svg.demolab.com/?font=JetBrains+Mono&weight=600"
        "&size=19&duration=2600&pause=900&color=77C3FF&center=true&vCenter=true"
        f"&width=820&lines=Building+connected+systems;{animated_line}"
    )
    badges = []
    for language in languages:
        color, logo = LANGUAGE_BADGES.get(language, ("6C63FF", "github"))
        badge_url = (
            f"https://img.shields.io/badge/{quote(language, safe='')}-{color}"
            f"?style=for-the-badge&logo={logo}&logoColor=white"
        )
        badges.append(f'<img src="{badge_url}" alt="{escape(language, quote=True)}" />')
    return (
        f'<img src="{typing_url}" alt="Animated primary language stack" />'
        "<br /><br />\n"
        + "\n".join(badges)
    )


def replace_section(readme, name, content):
    start_marker, end_marker = MARKERS[name]
    if readme.count(start_marker) != 1 or readme.count(end_marker) != 1:
        raise RuntimeError(f"Expected exactly one pair of {name} markers in README.md")
    start = readme.index(start_marker) + len(start_marker)
    end = readme.index(end_marker)
    if start >= end:
        raise RuntimeError(f"Invalid order for {name} markers in README.md")
    return readme[:start] + "\n" + content + "\n" + readme[end:]


def main():
    repositories = fetch_repositories()
    readme = README.read_text(encoding="utf-8")
    readme = replace_section(readme, "projects", format_projects(repositories))
    readme = replace_section(readme, "languages", format_languages(repositories))
    README.write_text(readme, encoding="utf-8")
    print(f"Refreshed profile data from {len(repositories)} public non-fork repositories.")


if __name__ == "__main__":
    main()
