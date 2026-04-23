import argparse
import base64
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, NavigableString, Tag


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def compact_text(value: str) -> str:
    return re.sub(r"\s+", "", value)


def decode_protected_content(value: str) -> str:
    if not value:
        return ""

    normalized = compact_text(value)
    translation = {
        "@": "CAg",
        "!": "W5",
        "*": "CAgI",
        "$": "dGhl",
        "%": "YXN",
        "&": "YW",
    }
    for old, new in translation.items():
        normalized = normalized.replace(old, new)

    try:
        decoded_bytes = base64.b64decode(normalized)
    except Exception:
        return ""

    return decoded_bytes.decode("utf-8", errors="replace")


def get_plain_text(node: Tag | NavigableString) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    if node.name in {"rt", "rp"}:
        return ""
    parts: list[str] = []
    for child in node.children:
        parts.append(get_plain_text(child))
    return "".join(parts)


def get_furigana_text(node: Tag | NavigableString) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    if node.name in {"rt", "rp"}:
        return ""
    if node.name == "ruby":
        kanji_parts: list[str] = []
        for child in node.children:
            if isinstance(child, NavigableString):
                kanji_parts.append(str(child))
            elif isinstance(child, Tag) and child.name not in {"rt", "rp"}:
                kanji_parts.append(get_plain_text(child))
        kanji = compact_text("".join(kanji_parts))
        reading = compact_text("".join(rt.get_text("", strip=True) for rt in node.find_all("rt")))
        if kanji and reading:
            return f"{kanji}[{reading}]"
        return kanji
    parts: list[str] = []
    for child in node.children:
        parts.append(get_furigana_text(child))
    return "".join(parts)


def get_reading_text(node: Tag | NavigableString) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    if node.name in {"rt", "rp"}:
        return ""
    if node.name == "ruby":
        reading = compact_text("".join(rt.get_text("", strip=True) for rt in node.find_all("rt")))
        if reading:
            return reading
    parts: list[str] = []
    for child in node.children:
        parts.append(get_reading_text(child))
    return "".join(parts)


def clone_content_block(tv: Tag) -> Tag | None:
    clone = BeautifulSoup(str(tv), "html.parser").find("div", class_="tuvung")
    if clone is None:
        return None
    marker = clone.find("div", class_="viduseq")
    if marker:
        marker.decompose()
    relation = clone.find("span", class_="lienquan")
    if relation:
        relation.decompose()
    return clone


def parse_ruby_pairs(scope: Tag) -> list[dict[str, str]]:
    pairs: list[dict[str, str]] = []
    for ruby in scope.find_all("ruby"):
        reading = clean_text(" ".join(rt.get_text(" ", strip=True) for rt in ruby.find_all("rt")))
        kanji_parts: list[str] = []
        for child in ruby.children:
            if isinstance(child, NavigableString):
                kanji_parts.append(str(child))
            elif isinstance(child, Tag) and child.name not in {"rt", "rp"}:
                kanji_parts.append(child.get_text("", strip=True))
        kanji = clean_text("".join(kanji_parts))
        if kanji or reading:
            pairs.append({"kanji": kanji, "reading": reading})
    return pairs


def next_nghiavidu_text(node: Tag) -> str:
    for sibling in node.next_siblings:
        if isinstance(sibling, NavigableString):
            continue
        if not isinstance(sibling, Tag):
            continue
        classes = sibling.get("class", [])
        if "nghiavidu" in classes:
            return clean_text(sibling.get_text(" ", strip=True))
        if "tuvung" in classes:
            return ""
    return ""


def find_direct_child_by_class_prefix(parent: Tag, prefixes: tuple[str, ...]) -> Tag | None:
    for child in parent.find_all(recursive=False):
        classes = child.get("class", [])
        if not classes:
            continue
        if any(
            class_name == prefix or class_name.startswith(prefix)
            for class_name in classes
            for prefix in prefixes
        ):
            return child
    return None


def parse_item(boxtv: Tag) -> dict[str, Any]:
    term_block = boxtv.find("div", class_="tuvung", recursive=False)
    hanviet_block = find_direct_child_by_class_prefix(boxtv, ("hanviet",))
    meaning_block = find_direct_child_by_class_prefix(boxtv, ("nghia",))
    vidubox = boxtv.find("div", class_="vidubox", recursive=False)

    term_text = clean_text(term_block.get_text(" ", strip=True)) if term_block else ""
    index_match = re.search(r"(\d+)\.", term_text)
    item_index = int(index_match.group(1)) if index_match else None

    term_node = term_block.find("b") if term_block else None
    if term_node is None:
        term_node = term_block

    term_jp = compact_text(get_plain_text(term_node)) if term_node else ""
    term_furigana = compact_text(get_furigana_text(term_node)) if term_node else ""
    term_reading = compact_text(get_reading_text(term_node)) if term_node else ""

    examples: list[dict[str, Any]] = []
    related: list[dict[str, str]] = []

    if vidubox:
        for tv in vidubox.select(".tuvung"):
            viduseq = tv.find("div", class_="viduseq")
            relation = tv.find("span", class_="lienquan")

            tv_clone = clone_content_block(tv)
            if tv_clone is None:
                continue

            body_text = compact_text(get_plain_text(tv_clone))
            body_furigana = compact_text(get_furigana_text(tv_clone))

            if viduseq:
                order_match = re.search(r"\d+", viduseq.get_text(" ", strip=True))
                order = int(order_match.group(0)) if order_match else None
                examples.append(
                    {
                        "order": order,
                        "jp": body_text,
                        "furigana": body_furigana,
                        "vi": next_nghiavidu_text(tv),
                    }
                )
            elif relation:
                related.append(
                    {
                        "type": clean_text(relation.get_text(" ", strip=True)),
                        "expr": body_text,
                        "furigana": body_furigana,
                        "meaning_vi": next_nghiavidu_text(tv),
                    }
                )

    return {
        "index": item_index,
        "term": {
            "jp": term_jp,
            "furigana": term_furigana,
            "reading": term_reading,
            "raw": term_text,
        },
        "hanviet": clean_text(hanviet_block.get_text(" ", strip=True)).upper() if hanviet_block else "",
        "meaning_vi": clean_text(meaning_block.get_text(" ", strip=True)) if meaning_block else "",
        "examples": examples,
        "related": related,
    }


def infer_root_from_boxtv(soup: BeautifulSoup) -> Tag | None:
    boxtv_nodes = soup.select("div.boxtv")
    if not boxtv_nodes:
        return None

    for boxtv in boxtv_nodes:
        parent = boxtv.parent
        while isinstance(parent, Tag):
            if len(parent.select(":scope > .boxtv")) >= 2:
                return parent
            parent = parent.parent

    parent = boxtv_nodes[0].parent
    return parent if isinstance(parent, Tag) else None


def parse_document(html: str, source_url: str = "") -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")

    title_node = soup.select_one(".entry-header .entry-title")
    title_text = clean_text(title_node.get_text(" ", strip=True)) if title_node else ""

    root = soup.select_one(".ykhp-protected-content")
    if root is None:
        root = infer_root_from_boxtv(soup)
    if root is None:
        raise ValueError("Khong tim thay root content chua .boxtv")

    if not root.select_one(":scope > .boxtv"):
        protected = root.get("data-ykhp", "").strip()
        decoded_html = decode_protected_content(protected)
        if decoded_html:
            fragment = BeautifulSoup(decoded_html, "html.parser")
            root.clear()
            for child in list(fragment.contents):
                root.append(child)

    audio_src = ""
    audio_source = root.select_one(
        ".ppq-audio-player audio source[type='audio/mpeg'], audio source[type='audio/mpeg']"
    )
    if audio_source:
        raw_src = audio_source.get("src", "").strip()
        audio_src = urljoin(source_url, raw_src) if source_url else raw_src

    items = [parse_item(boxtv) for boxtv in root.select(":scope > .boxtv")]

    return {
        "source_url": source_url,
        "title": title_text,
        "audio": {"src": audio_src},
        "total_items": len(items),
        "items": items,
    }


def crawl_from_url(url: str, timeout: int) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    }
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or response.encoding
    return response.text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crawler tu vung Mimikara Goi N2 -> JSON")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="URL trang can crawl")
    group.add_argument("--html-file", help="File HTML local de parse")
    parser.add_argument("-o", "--output", help="Duong dan file JSON output")
    parser.add_argument("--timeout", type=int, default=20, help="Timeout request (giay)")
    parser.add_argument("--indent", type=int, default=2, help="So space de pretty JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    source_url = args.url or ""
    if args.url:
        html = crawl_from_url(args.url, args.timeout)
    else:
        html = Path(args.html_file).read_text(encoding="utf-8")

    data = parse_document(html, source_url=source_url)

    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.output:
        output_path = Path(args.output)
    else:
        title = data.get("title", "")
        output_path = output_dir / Path(f"{title}.json")

    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=args.indent),
        encoding="utf-8",
    )

    print(f"Da luu JSON: {output_path}")
    print(f"Tong so tu: {data['total_items']}")


if __name__ == "__main__":
    main()
