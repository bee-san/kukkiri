#!/usr/bin/env python3
"""
Personal dictionary enrichment for Kukkiri (Sankoku 8 en-jp + Daijirin 4 en-jp):
  1. Builds crisp, scannable short `MainDefinition` glosses (while full JMdict stays in Glossary).
  2. Extracts cleanly formatted semantic HTML for Sankoku 8 & Daijirin 4 (EN + JP split into
     separate spans so cards can toggle EN+JP / EN / JP, zero broken SVG/image tags).
  3. Recovers missing pitch accent positions from Sankoku 8 & Daijirin 4 headwords.
  4. Extracts verified intransitive (`vi`) / transitive (`vt`) tags for vocab pair contrasts.

Caches extracted entries for the deck's vocabulary in `build/personal_dicts_cache.json` so
repeated deck builds run in <1s instead of re-reading 185 MB of Yomitan ZIPs.
"""

from __future__ import annotations

import collections
import html
import json
import re
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_DOWNLOADS = Path.home() / "Downloads"
DEFAULT_SANKOKU_ZIP = DEFAULT_DOWNLOADS / "sankoku8-gpt-5.6-luna v2 en-jp.zip"
DEFAULT_DAIJIRIN_ZIP = DEFAULT_DOWNLOADS / "daijirin4-gpt-6-luna-en-jp-v3.zip"
DEFAULT_CACHE_PATH = Path(__file__).resolve().parent.parent / "build" / "personal_dicts_cache.json"

SMALL_KANA = set("ぁぃぅぇぉゃゅょゎァィゥェォャュョヮ")
MORA_BASE_RE = re.compile(r"[\u3041-\u3096\u30a1-\u30f6ー]")
JP_CHAR_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fff\u3400-\u4dbf]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")
EMPTY_PARENS_RE = re.compile(r"\s*\(\s*\)|\s*（\s*）")
MULTI_SPACE_RE = re.compile(r"\s{2,}")


def to_hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in (s or ""))


def mora_count(kana: str) -> int:
    s = to_hira(kana)
    return sum(1 for c in s if MORA_BASE_RE.match(c) and c not in SMALL_KANA)


def _split_outside_parens(text: str, sep: str) -> list[str]:
    """Split `text` on `sep` only when outside parentheses/brackets."""
    parts: list[str] = []
    depth = 0
    buf: list[str] = []
    for ch in text:
        if ch in "([（":
            depth += 1
        elif ch in ")]）" and depth > 0:
            depth -= 1
        if ch == sep and depth == 0:
            part = "".join(buf).strip()
            if part:
                parts.append(part)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def shorten_main_def(main_def: str, in_manabi: bool = False, max_len: int = 52) -> str:
    """
    Turn verbose JMdict MainDefinition walls into an instant-scan gloss while preserving
    the core meaning (full JMdict senses remain one click away in the JMdict tab).
    """
    s = re.sub(r"\s+", " ", (main_def or "").strip())
    if not s or in_manabi or len(s) <= max_len:
        return s

    # 1. Start with the primary semicolon-separated sense (never splitting inside parentheses!).
    semi_parts = _split_outside_parens(s, ";")
    cand = semi_parts[0] if semi_parts else s
    if len(cand) <= max_len:
        # If the first sense is super short (e.g. "look, glimpse"), we can append a short second sense if it fits.
        if len(semi_parts) > 1 and len(cand) + 2 + len(semi_parts[1]) <= max_len:
            return f"{cand}; {semi_parts[1]}"
        return cand

    # 2. Drop long explanatory parentheticals like "(esp. in contrast to the past)", "(of a ...)", "(or other)".
    def _strip_verbose_paren(text: str) -> str:
        out = re.sub(r"\s*\((?:esp\.|usu\.|e\.g\.|i\.e\.|often|sometimes|used|lit\.|fig\.|or other|in contrast|as opposed)[^)]*\)", "", text, flags=re.I)
        out = re.sub(r"\s*\([^)]{14,}\)", "", out)
        out = re.sub(r"\s+([,;])", r"\1", out)
        return re.sub(r"\s+", " ", out).strip(" ,;")

    cand_clean = _strip_verbose_paren(cand)
    if cand_clean and len(cand_clean) <= max_len:
        return cand_clean

    # 3. Take the first 2–3 comma-separated glosses from the primary sense that fit cleanly.
    src = cand_clean or cand
    parts = _split_outside_parens(src, ",")

    if len(parts) > 1:
        acc: list[str] = []
        for p in parts:
            nxt = ", ".join(acc + [p])
            if acc and len(nxt) > max_len:
                break
            acc.append(p)
            if len(acc) >= 3:
                break
        joined = ", ".join(acc).strip(" ,;")
        if joined and len(joined) <= max_len + 12:
            return joined

    # 4. Still long (single-clause gloss): strip any remaining parentheticals as last clean trim.
    no_paren = re.sub(r"\s*\([^)]*\)", "", src).strip(" ,;")
    if no_paren and len(no_paren) >= 12 and len(no_paren) < len(src):
        return no_paren
    return src


KANJI_SENSE_NUM = {"一": " [1]", "二": " [2]", "三": " [3]", "四": " [4]", "五": " [5]", "六": " [6]", "七": " [7]", "八": " [8]", "九": " [9]", "十": " [10]"}


def _extract_plain(node: Any) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(_extract_plain(x) for x in node)
    if isinstance(node, dict):
        if node.get("tag") == "img":
            title = node.get("title") or ""
            if title in KANJI_SENSE_NUM:
                return KANJI_SENSE_NUM[title]
            return title if len(title) <= 4 else ""
        return _extract_plain(node.get("content", ""))
    return ""


def _tidy_text(s: str) -> str:
    s = EMPTY_PARENS_RE.sub("", s)
    s = re.sub(r"\s+([,.;:!?。、」』）])", r"\1", s)
    s = re.sub(r"([「『（])\s+", r"\1", s)
    s = MULTI_SPACE_RE.sub(" ", s)
    return s.strip()


JP_START_RE = re.compile(
    r'^[(\[「『（〔〈《【"\'“”\s]*(?:[A-Z0-9]{1,4}(?=[\u3040-\u30ff\u4e00-\u9fff]))?[\u3040-\u30ff\u4e00-\u9fff]'
)


def _split_en_jp_gloss(content: Any) -> tuple[str, str]:
    """
    Split a `語釈` structured-content node from `sankoku8 en-jp` / `daijirin4 en-jp`
    into `(english_text, japanese_text)`.

    In both GPT-Luna en-jp dictionaries, `語釈` contains English segments followed by a
    `" "` string token and then the original Japanese definition.
    """
    if isinstance(content, str):
        parts = [content]
    elif isinstance(content, list):
        parts = content
    else:
        parts = [content]

    # Look for an explicit single-space boundary token between EN prefix and JP suffix (or duplicated JP-only stub).
    split_idx = None
    for i, item in enumerate(parts):
        if item == " " and i > 0 and i < len(parts) - 1:
            left = _tidy_text(_extract_plain(parts[:i]))
            right = _tidy_text(_extract_plain(parts[i + 1 :]))
            # Deduplicate identical JP-only abbreviations like `←大学. ←大学。`
            if left and right and not LATIN_WORD_RE.search(left) and left.rstrip(".。 ") == right.rstrip(".。 "):
                return "", right
            if LATIN_WORD_RE.search(left) and JP_CHAR_RE.search(right):
                # Ensure the right side actually starts as Japanese (allowing short acronyms like `SFなどで` or `(お)い茂る`).
                if JP_START_RE.match(right):
                    split_idx = i
                    break

    if split_idx is not None:
        en = _tidy_text(_extract_plain(parts[:split_idx]))
        jp = _tidy_text(_extract_plain(parts[split_idx + 1 :]))
        return en, jp

    # Fallback: flatten and split at the first `. ` / `; ` / `.” ` / `?) ` followed immediately by Japanese text.
    full = _tidy_text(_extract_plain(parts))
    if not full:
        return "", ""
    # Deduplicate flat `X. X。` Japanese-only stubs
    m_dup = re.match(r"^([^A-Za-z]{2,40})[.。]\s+\1[.。]?$", full)
    if m_dup:
        return "", m_dup.group(1) + "。"
    m = re.search(
        r'(?<=[.!?;”"\)\]])\s+(?=[(\[「『（〔〈《【\u3040-\u30ff\u4e00-\u9fff]|(?:[A-Z0-9]{1,4}[\u3040-\u30ff\u4e00-\u9fff]))',
        full,
    )
    if m:
        left = full[: m.start()].strip()
        right = full[m.end() :].strip()
        if LATIN_WORD_RE.search(left) and JP_CHAR_RE.search(right):
            return left, right
    if LATIN_WORD_RE.search(full) and not JP_CHAR_RE.search(full[:20]):
        return full, ""
    return "", full


def _find_nodes_by_name(node: Any, names: set[str], out: list[dict]) -> None:
    if isinstance(node, dict):
        nm = (node.get("data") or {}).get("name")
        if nm in names:
            out.append(node)
            return
        _find_nodes_by_name(node.get("content"), names, out)
    elif isinstance(node, list):
        for x in node:
            _find_nodes_by_name(x, names, out)


def _find_all_nodes_by_name(node: Any, names: set[str], out: list[dict]) -> None:
    if isinstance(node, dict):
        nm = (node.get("data") or {}).get("name")
        if nm in names:
            out.append(node)
        _find_all_nodes_by_name(node.get("content"), names, out)
    elif isinstance(node, list):
        for x in node:
            _find_all_nodes_by_name(x, names, out)


def _extract_sankoku_pitch(rows: list[list], rdg: str) -> str:
    mc = mora_count(rdg)
    if mc <= 0:
        return ""
    for row in rows:
        mks: list[dict] = []
        _find_all_nodes_by_name(row[5], {"見出仮名", "子見出仮名", "アクセント表記"}, mks)
        for mk in mks:
            moras = 0
            found_acc: int | None = None
            has_heiban = False

            def walk(n: Any) -> None:
                nonlocal moras, found_acc, has_heiban
                if isinstance(n, str):
                    for ch in n:
                        if ch in SMALL_KANA or ch in "・-―‐":
                            continue
                        if MORA_BASE_RE.match(ch):
                            moras += 1
                elif isinstance(n, list):
                    for x in n:
                        walk(x)
                elif isinstance(n, dict):
                    nm = (n.get("data") or {}).get("name")
                    if nm == "アクセント":
                        if found_acc is None:
                            found_acc = moras
                        return
                    if nm == "平板":
                        has_heiban = True
                        return
                    walk(n.get("content"))

            walk(mk.get("content"))
            if found_acc is not None and 0 <= found_acc <= mc:
                return str(found_acc)
            if has_heiban:
                return "0"
    return ""


def _extract_daijirin_pitch(rows: list[list], rdg: str) -> str:
    mc = mora_count(rdg)
    if mc <= 0:
        return ""
    for row in rows:
        accs: list[dict] = []
        _find_all_nodes_by_name(row[5], {"accent"}, accs)
        for a in accs:
            m = re.search(r"(\d+)", _extract_plain(a))
            if m and 0 <= int(m.group(1)) <= mc:
                return m.group(1)
    return ""


def _extract_transitivity(sk_rows: list[list], dj_rows: list[list]) -> str:
    """Return 'vi', 'vt', 'both', or '' using authoritative POS tags in Sankoku 8 / Daijirin 4."""
    for src in (sk_rows, dj_rows):
        for row in src:
            pos_nodes: list[dict] = []
            _find_all_nodes_by_name(row[5], {"品詞"}, pos_nodes)
            joined = " ".join(_extract_plain(n) for n in pos_nodes)
            if not joined:
                continue
            has_both = bool(re.search(r"自他", joined))
            has_vi = has_both or bool(re.search(r"自[五一上下変サカ]|自動", joined))
            has_vt = has_both or bool(re.search(r"他[五一上下変サカ]|他動", joined))
            if has_vi and has_vt:
                return "both"
            if has_vi:
                return "vi"
            if has_vt:
                return "vt"
    return ""


def _format_example(ex_text: str) -> str:
    t = _tidy_text(ex_text)
    if not t:
        return ""
    # Trim very long classical literature citations after `／` in Daijirin.
    if "／" in t and len(t) > 52:
        t = t.split("／", 1)[0].rstrip("」 ") + ("」" if t.startswith("「") else "")
    esc = html.escape(t)
    esc = esc.replace("━", '<span class="kv-de-hw">━</span>').replace("―", '<span class="kv-de-hw">―</span>')
    return esc


def _render_dict_entry(
    rows: list[list],
    kind: str,
    max_senses: int = 6,
    max_examples_per_sense: int = 2,
    max_html_chars: int = 2600,
) -> str:
    """
    Render Sankoku 8 (`kind='sankoku'`) or Daijirin 4 (`kind='daijirin'`) rows into compact,
    styled semantic HTML with separate `.kv-de-en` and `.kv-de-jp` spans.
    """
    if not rows:
        return ""

    # Filter out bare idiom/proverb link stubs (Daijirin rows tagged "句" with only links).
    main_rows = [r for r in rows if (r[2] or "").strip() != "句"]
    if not main_rows:
        return ""

    # Pick the richest row (first non-stub entry; if multiple homophone entries exist for the same spelling+reading, keep up to 2).
    selected = main_rows[:2]
    blocks: list[str] = []

    for row in selected:
        root = row[5]
        # Meta header: POS, importance rank (Sankoku), pitch badge (Daijirin).
        pos_nodes: list[dict] = []
        _find_all_nodes_by_name(root, {"品詞"}, pos_nodes)
        pos_vals: list[str] = []
        for pn in pos_nodes:
            pt = _tidy_text(_extract_plain(pn))
            if pt and pt not in pos_vals:
                pos_vals.append(pt)
            if len(pos_vals) >= 3:
                break

        meta_chips: list[str] = []
        if kind == "sankoku":
            ranks: list[dict] = []
            _find_all_nodes_by_name(root, {"rank3", "rank2"}, ranks)
            for rk in ranks[:1]:
                rnm = (rk.get("data") or {}).get("name")
                if rnm == "rank3":
                    meta_chips.append('<span class="kv-de-badge is-core">Core</span>')
                elif rnm == "rank2":
                    meta_chips.append('<span class="kv-de-badge is-key">Common</span>')
        if pos_vals:
            meta_chips.append(f'<span class="kv-de-pos">{html.escape(" · ".join(pos_vals))}</span>')

        if kind == "daijirin":
            accs: list[dict] = []
            _find_all_nodes_by_name(root, {"accent"}, accs)
            acc_strs = []
            for a in accs[:2]:
                at = _tidy_text(_extract_plain(a))
                if at and at not in acc_strs:
                    acc_strs.append(at)
            if acc_strs:
                meta_chips.append(f'<span class="kv-de-acc">{html.escape(" ".join(acc_strs))}</span>')

        # Collect senses cleanly.
        sense_names = {"語義"} if kind == "sankoku" else {"語義G"}
        sense_nodes: list[dict] = []
        _find_all_nodes_by_name(root, sense_names, sense_nodes)

        senses_html: list[str] = []
        if sense_nodes:
            for snode in sense_nodes[:max_senses]:
                num_nodes: list[dict] = []
                _find_nodes_by_name(snode, {"語義番号", "語義Gnum"}, num_nodes)
                snum = _tidy_text(_extract_plain(num_nodes[0])) if num_nodes else ""

                gloss_nodes: list[dict] = []
                _find_nodes_by_name(snode, {"語釈"}, gloss_nodes)
                if not gloss_nodes:
                    # Daijirin sometimes nests sub-senses (㋐/㋑) inside 語義G without a top 語釈.
                    _find_all_nodes_by_name(snode, {"語釈"}, gloss_nodes)
                if not gloss_nodes:
                    continue

                en_parts: list[str] = []
                jp_parts: list[str] = []
                for gn in gloss_nodes[:2]:
                    en, jp = _split_en_jp_gloss(gn.get("content", ""))
                    if en:
                        en_parts.append(en)
                    if jp:
                        jp_parts.append(jp)
                en_txt = " ".join(en_parts).strip()
                jp_txt = " ".join(jp_parts).strip()
                if not en_txt and not jp_txt:
                    continue

                # Examples inside this sense.
                ex_nodes: list[dict] = []
                _find_all_nodes_by_name(snode, {"用例G", "用例"}, ex_nodes)
                ex_items: list[str] = []
                seen_ex: set[str] = set()
                for xn in ex_nodes:
                    # Avoid double-counting nested 用例 inside 用例G.
                    if (xn.get("data") or {}).get("name") == "用例G":
                        raw_ex = _extract_plain(xn)
                    else:
                        raw_ex = _extract_plain(xn)
                    fmt = _format_example(raw_ex)
                    if fmt and fmt not in seen_ex:
                        # Skip if this text is already a substring of an already-added example (用例G wrapping 用例).
                        if any(fmt in prev or prev in fmt for prev in seen_ex):
                            continue
                        seen_ex.add(fmt)
                        ex_items.append(fmt)
                    if len(ex_items) >= max_examples_per_sense:
                        break

                # Antonym / note tags if present.
                ant_nodes: list[dict] = []
                _find_all_nodes_by_name(snode, {"対義語G", "類義語G"}, ant_nodes)
                ant_txt = " ".join(_tidy_text(_extract_plain(an)) for an in ant_nodes[:2]).strip()

                line_parts = []
                if snum:
                    line_parts.append(f'<span class="kv-de-num">{html.escape(snum)}</span>')
                body_parts = []
                if en_txt and jp_txt:
                    body_parts.append(f'<span class="kv-de-en">{html.escape(en_txt)}</span>')
                    body_parts.append(f'<span class="kv-de-jp">{html.escape(jp_txt)}</span>')
                elif en_txt:
                    body_parts.append(f'<span class="kv-de-both">{html.escape(en_txt)}</span>')
                elif jp_txt:
                    body_parts.append(f'<span class="kv-de-both">{html.escape(jp_txt)}</span>')
                if ant_txt:
                    body_parts.append(f'<span class="kv-de-rel">{html.escape(ant_txt)}</span>')
                if ex_items:
                    ex_spans = "".join(f'<span class="kv-de-ex">{x}</span>' for x in ex_items)
                    body_parts.append(f'<div class="kv-de-exs">{ex_spans}</div>')
                line_parts.append(f'<div class="kv-de-body">{"".join(body_parts)}</div>')
                senses_html.append(f'<div class="kv-de-sense">{"".join(line_parts)}</div>')

            if len(sense_nodes) > max_senses:
                senses_html.append(f'<div class="kv-de-more">+{len(sense_nodes) - max_senses} more senses</div>')
        else:
            # Flat entry (e.g., short cross-reference or single-gloss entry without 語義 wrapper).
            gloss_nodes = []
            _find_all_nodes_by_name(root, {"語釈"}, gloss_nodes)
            if gloss_nodes:
                en, jp = _split_en_jp_gloss(gloss_nodes[0].get("content", ""))
                if en or jp:
                    bp = []
                    if en:
                        bp.append(f'<span class="kv-de-en">{html.escape(en)}</span>')
                    if jp:
                        bp.append(f'<span class="kv-de-jp">{html.escape(jp)}</span>')
                    senses_html.append(f'<div class="kv-de-sense"><div class="kv-de-body">{"".join(bp)}</div></div>')

        if not senses_html:
            continue
        meta_html = f'<div class="kv-de-meta">{"".join(meta_chips)}</div>' if meta_chips else ""
        block = f'<div class="kv-de-entry">{meta_html}{"".join(senses_html)}</div>'
        if blocks and sum(len(b) for b in blocks) + len(block) > max_html_chars:
            break
        blocks.append(block)

    return "".join(blocks)


KANJI_ONLY_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
HEADWORD_NOISE_RE = re.compile(r"[＝・･\s]")


def _is_subseq(sub: list[str], seq: list[str]) -> bool:
    it = iter(seq)
    return all(ch in it for ch in sub)


def _is_safe_variant(expr: str, cand_expr: str) -> bool:
    """
    True when `cand_expr` (sharing the exact same reading) is a genuine okurigana / kanji-spelling
    variant of `expr` (e.g. 見つかる <-> 見付かる, 大げさ <-> 大袈裟, 気合い <-> 気合, お前 <-> 御前).
    """
    if not expr or not cand_expr:
        return False
    eks = KANJI_ONLY_RE.findall(expr)
    cks = KANJI_ONLY_RE.findall(cand_expr)
    if not eks:
        return False
    # Exact match after stripping punctuation/markers
    if expr == cand_expr:
        return True
    # Case 1: expr starts with kanji -> candidate must start with the SAME first kanji and preserve all kanji of expr in order
    if KANJI_ONLY_RE.match(expr[0]):
        if not cand_expr.startswith(expr[0]):
            return False
        if not _is_subseq(eks, cks):
            return False
        # Guard against matching a totally different compound when expr is a single kanji + kana (e.g. avoid unrelated suffix)
        if abs(len(cand_expr) - len(expr)) > 3:
            return False
        return True
    # Case 2: expr starts with kana (e.g. あの人 -> 彼の人, お前 -> 御前, いつの間に -> 何時の間に, やる気 -> 遣る気, ヶ月 -> か月)
    if _is_subseq(eks, cks) and len(cand_expr) <= len(expr) + 1:
        # Must end with the same character (kanji or kana) to stay anchored to the exact word/phrase
        if expr[-1] == cand_expr[-1]:
            return True
    return False


def build_personal_dict_cache(
    vocab_items: list[dict],
    sankoku_zip: Path = DEFAULT_SANKOKU_ZIP,
    daijirin_zip: Path = DEFAULT_DAIJIRIN_ZIP,
    cache_path: Path = DEFAULT_CACHE_PATH,
    force_rebuild: bool = False,
) -> dict[str, dict[str, str]]:
    """
    Build or load cached per-word `{sankoku, daijirin, pitch, transitivity}` keyed by `expr|reading`.
    Returns empty dict gracefully if neither personal dictionary ZIP is present on disk.
    """
    keys_needed = {f"{v['expr']}|{to_hira(v['primary_reading'])}" for v in vocab_items}
    sig = {
        "sk": sankoku_zip.stat().st_mtime_ns if sankoku_zip.is_file() else 0,
        "dj": daijirin_zip.stat().st_mtime_ns if daijirin_zip.is_file() else 0,
        "v": 4,
    }
    if not force_rebuild and cache_path.is_file():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("sig") == sig and keys_needed.issubset(cached.get("entries", {}).keys()):
                return cached["entries"]
        except Exception:
            pass

    if not sankoku_zip.is_file() and not daijirin_zip.is_file():
        return {}

    wanted_exprs = {v["expr"] for v in vocab_items}
    wanted_rdgs = {to_hira(v["primary_reading"]) for v in vocab_items}

    def load_zip(zpath: Path) -> tuple[dict[tuple[str, str], list], dict[str, list], dict[str, list]]:
        by_pair: dict[tuple[str, str], list] = collections.defaultdict(list)
        by_expr: dict[str, list] = collections.defaultdict(list)
        by_rdg: dict[str, list] = collections.defaultdict(list)
        if not zpath.is_file():
            return by_pair, by_expr, by_rdg
        with zipfile.ZipFile(zpath) as z:
            tbs = sorted(
                (n for n in z.namelist() if n.startswith("term_bank_") and n.endswith(".json")),
                key=lambda x: int(x.split("_")[-1].split(".")[0]),
            )
            for bn in tbs:
                for row in json.loads(z.read(bn)):
                    raw_expr = row[0]
                    norm_expr = HEADWORD_NOISE_RE.sub("", raw_expr)
                    rdg = to_hira(row[1])
                    if norm_expr in wanted_exprs:
                        by_pair[(norm_expr, rdg)].append(row)
                        by_expr[norm_expr].append(row)
                    if rdg in wanted_rdgs and norm_expr != rdg:
                        by_rdg[rdg].append((norm_expr, row))
        return by_pair, by_expr, by_rdg

    sk_pair, sk_expr, sk_rdg = load_zip(sankoku_zip)
    dj_pair, dj_expr, dj_rdg = load_zip(daijirin_zip)

    def pick_rows(
        expr: str,
        rdg: str,
        by_pair: dict[tuple[str, str], list],
        by_expr: dict[str, list],
        by_rdg: dict[str, list],
        kind: str,
    ) -> tuple[list[list], str]:
        # 1. Exact (normalized expr, rdg) match
        rows = by_pair.get((expr, rdg)) or []
        if not rows and len(by_expr.get(expr, [])) == 1:
            only_r = to_hira(by_expr[expr][0][1])
            if not only_r or only_r == rdg:
                rows = by_expr[expr]
        rendered = _render_dict_entry(rows, kind) if rows else ""
        if rendered:
            return rows, rendered

        # 2. Safe same-reading okurigana/kanji variant fallback (e.g. 見つかる -> 見付かる, 大げさ -> 大袈裟)
        cand_groups: dict[str, list[list]] = {}
        for c_expr, c_row in by_rdg.get(rdg, []):
            if c_expr != expr and _is_safe_variant(expr, c_expr):
                cand_groups.setdefault(c_expr, []).append(c_row)
        # Prefer closest-length headword first
        for c_expr in sorted(cand_groups, key=lambda ce: (abs(len(ce) - len(expr)), ce)):
            c_rows = cand_groups[c_expr]
            c_html = _render_dict_entry(c_rows, kind)
            if c_html:
                return c_rows, c_html
        return rows, rendered

    entries: dict[str, dict[str, str]] = {}
    for v in vocab_items:
        expr = v["expr"]
        rdg = to_hira(v["primary_reading"])
        key = f"{expr}|{rdg}"
        if key in entries:
            continue

        sk_rows, sk_html = pick_rows(expr, rdg, sk_pair, sk_expr, sk_rdg, "sankoku")
        dj_rows, dj_html = pick_rows(expr, rdg, dj_pair, dj_expr, dj_rdg, "daijirin")
        pitch = _extract_sankoku_pitch(sk_rows, rdg) or _extract_daijirin_pitch(dj_rows, rdg)
        trans = _extract_transitivity(sk_rows, dj_rows)

        entries[key] = {
            "sk": sk_html,
            "dj": dj_html,
            "pitch": pitch,
            "trans": trans,
        }

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps({"sig": sig, "entries": entries}, ensure_ascii=False), encoding="utf-8")
    return entries


if __name__ == "__main__":
    cur = json.loads(Path("build/curriculum_i1.json").read_text(encoding="utf-8"))
    vocab = [x for x in cur["items"] if x["kind"] == "vocab"]
    entries = build_personal_dict_cache(vocab, force_rebuild=True)
    sk_n = sum(1 for e in entries.values() if e["sk"])
    dj_n = sum(1 for e in entries.values() if e["dj"])
    p_n = sum(1 for e in entries.values() if e["pitch"])
    tr_n = sum(1 for e in entries.values() if e["trans"] in ("vi", "vt"))
    print(f"Cached {len(entries)} entries: Sankoku8={sk_n}, Daijirin4={dj_n}, Pitch={p_n}, vi/vt={tr_n}")
