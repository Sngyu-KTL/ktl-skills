"""Inspect HWPX public-document formatting. Reads the packages and writes to stdout only."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import json
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile


BODY = re.compile(r"^\s*([ㅇ○◦])(?:\s+|(?=\())(\([^()]{1,80}\))?")
NUMBER = re.compile(r"[+-]?[\d,.]+\s*(?:%|점|개|쪽|명|건|회|년|월|일|원|시간|분)?")
LABELS = {"구분", "영역", "단계", "순서", "번호", "등급", "수준", "유형", "항목", "기록항목", "기업유형"}
HEADER_HINTS = LABELS | {"기준", "확인", "용어", "쪽", "내용", "비고", "확인사항"}
LIMITATIONS = [
    "본문 기호, 목차, 표의 행, 열과 머리글 표시를 근거로 역할을 구분합니다. 분류가 불명확하면 검토 대상으로 남깁니다.",
    "한글의 실제 쪽 배치, 글자 잘림, 표 분할, 줄 끝의 단어, 목차 쪽번호는 인쇄 미리보기 또는 PDF에서 확인합니다.",
    "10pt와 3pt 빈 문단의 크기, 줄간격을 확인합니다. 문장의 의미에 따른 단계 구분과 간격 선택은 사람이 확인합니다.",
    "한 행짜리 제목 띠와 장식 표는 데이터 표 검사에서 제외합니다. 본문 셀의 열 역할이 불분명하면 정렬을 강제하지 않습니다.",
    "기준본 대조는 같은 문구의 ※ 주석과 내용이 일치하는 표에 적용합니다. 새로 쓰거나 삭제한 문장의 내용 보존은 별도 검토합니다.",
]


def local(tag):
    return tag.rsplit("}", 1)[-1]


def child(node, name):
    return node.find("{*}" + name) if node is not None else None


def attr(node, key, default=None):
    return node.get(key, default) if node is not None else default


def compact(text):
    return "".join(text.split())


def runs(paragraph):
    for run in paragraph.findall("{*}run"):
        text = "".join("".join(t.itertext()) for t in run.findall("{*}t"))
        if text:
            yield run, text


def words(paragraph):
    return "".join(text for _, text in runs(paragraph))


def props(node):
    return tuple(sorted(node.attrib.items())) if node is not None else ()


def native_property(style, name):
    """The HwpUnitChar case and its fallback may encode the same margin differently."""
    direct = child(style, name)
    if direct is not None:
        return direct
    for case in style.findall("./{*}switch/{*}case"):
        if any("HwpUnitChar" in value for value in case.attrib.values()):
            selected = child(case, name)
            if selected is not None:
                return selected
    return style.find("./{*}switch/{*}default/{*}" + name)


@dataclass(frozen=True)
class ParagraphStyle:
    align: str
    line: tuple
    margins: tuple


@dataclass(frozen=True)
class CharacterStyle:
    height: str
    bold: bool
    tracking: tuple
    faces: tuple
    detail: tuple


class Styles:
    def __init__(self, header):
        faces = {}
        for group in header.findall(".//{*}fontface"):
            lang = group.get("lang", "").lower()
            for font in group.findall("{*}font"):
                faces[lang, font.get("id")] = font.get("face", "")
        self.characters = {}
        for item in header.findall(".//{*}charPr"):
            resolved_faces = tuple((lang, faces.get((lang.lower(), fid), fid))
                                   for lang, fid in props(child(item, "fontRef")))
            detail = (child(item, "italic") is not None, item.get("textColor", "").upper(),
                      props(child(item, "ratio")), props(child(item, "relSz")),
                      props(child(item, "offset")), props(child(item, "underline")))
            self.characters[item.get("id")] = CharacterStyle(
                item.get("height"), child(item, "bold") is not None,
                props(child(item, "spacing")), resolved_faces, detail)
        self.paragraphs = {}
        for item in header.findall(".//{*}paraPr"):
            line = native_property(item, "lineSpacing")
            margin = native_property(item, "margin")
            margins = tuple((attr(child(margin, side), "value", "0"),
                             attr(child(margin, side), "unit", "HWPUNIT"))
                            for side in ("left", "intent", "right", "prev", "next"))
            self.paragraphs[item.get("id")] = ParagraphStyle(
                attr(child(item, "align"), "horizontal"),
                (attr(line, "type"), attr(line, "value")), margins)
        self.borders = {item.get("id"): item for item in header.findall(".//{*}borderFill")}

    def edge(self, cell, side):
        fill = self.borders.get(cell.get("borderFillIDRef"))
        return attr(child(fill, side + "Border"), "type")


class Report:
    def __init__(self):
        self.roles = Counter()
        self.groups = {}

    def record(self, level, rule, where, detail):
        key = (level, rule)
        group = self.groups.setdefault(key, {"level": level, "rule": rule, "count": 0,
                                             "examples": []})
        group["count"] += 1
        if len(group["examples"]) < 4:
            group["examples"].append({"location": where, "detail": detail})

    def require(self, good, rule, where, detail):
        if not good:
            self.record("error", rule, where, detail)


def check_style(report, style, where, percent, align=None):
    report.require(style.line == ("PERCENT", str(percent)), "문단 줄간격", where,
                   f"글자에 따라 {percent}% 필요, 현재 {style.line}")
    if align:
        report.require(style.align in align, "문단 정렬", where,
                       f"기대 {' 또는 '.join(align)}, 현재 {style.align}")


def check_size(report, style, where, points):
    report.require(style.height == str(points * 100), "글자 크기", where,
                   f"{points}pt 필요, 현재 {style.height} HWPUNIT")


def zero_tracking(style):
    return all(value == "0" for _, value in style.tracking)


def check_face(report, style, where, expected):
    face = dict(style.faces).get("hangul")
    if face and face != expected:
        report.record("review", "한글 글꼴", where, f"기본 {expected}, 현재 {face}. 지정 양식 확인")


def check_blank(paragraph, style, styles, report, where):
    blank_runs = paragraph.findall("{*}run")
    if not blank_runs or any(local(obj.tag) != "t" or list(obj) for run in blank_runs for obj in run):
        return
    if not all(local(obj.tag) in {"run", "linesegarray"} for obj in paragraph):
        return
    report.roles["빈 문단"] += 1
    check_style(report, style, where, 100)
    # A saved empty paragraph can contain a zero-length text node or an empty run.
    last = styles.characters[blank_runs[-1].get("charPrIDRef")]
    report.require(last.height in {"300", "1000"}, "빈 문단 크기", where,
                   f"3pt 또는 10pt 필요, 현재 {last.height} HWPUNIT")


def note_signature(paragraph, style, styles):
    # Adjacent runs with identical styling are equivalent even after a native save.
    spans = []
    for run, text in runs(paragraph):
        char = styles.characters[run.get("charPrIDRef")]
        if spans and spans[-1][0] == char:
            spans[-1] = (char, spans[-1][1] + len(text))
        else:
            spans.append((char, len(text)))
    return style, tuple(spans)


def check_text_role(paragraph, role, styles, report, where, match=None):
    style = styles.paragraphs[paragraph.get("paraPrIDRef")]
    report.roles[role] += 1
    check_style(report, style, where, 160, {"JUSTIFY"})
    report.require(all(value == "0" for value, unit in style.margins[3:]),
                   "문단 위, 아래 간격", where, "문단 자체의 위, 아래 간격 대신 실제 빈 문단 사용")
    offset = 0
    for run, text in runs(paragraph):
        end = offset + len(text)
        if text.strip():
            char = styles.characters[run.get("charPrIDRef")]
            check_size(report, char, where, 11 if role.endswith("주석") else 15)
            face = "맑은 고딕" if role.endswith("주석") else "HY헤드라인M" if role == "□ 소제목" else "휴먼명조"
            check_face(report, char, where, face)
            if match and offset < match.end():
                report.require(zero_tracking(char), "기호, 괄호 자간", where,
                               f"본문 기호부터 닫는 괄호까지 자간 0 필요 ({text[:24]})")
                if offset <= match.start(1) < end:
                    report.require(not char.bold, "본문 기호 굵기", where, "본문 기호는 보통 굵기")
                if match.group(2) and end > match.start(2) and offset < match.end(2):
                    report.require(char.bold, "괄호 명칭 굵게", where, match.group(2))
                    if end > match.end(2) and text[match.end(2)-offset:].strip():
                        report.record("review", "표제와 본문 글자 구간", where,
                                      "표제 뒤 본문까지 같은 굵은 글자로 지정됐는지 확인")
            elif role.endswith("주석"):
                report.require(not char.bold, "주석 굵기", where, "※ 해설은 보통 굵기")
                report.require(zero_tracking(char), "주석 자간", where, "※ 해설의 기본 자간은 0")
        offset = end
    if role == "본문 주석" and int(style.margins[1][0]) >= 0:
        report.record("review", "주석 내어쓰기", where, "원본의 들여쓰기와 실제 둘째 줄 시작 위치 확인")


def cell_text(cell):
    return "\n".join(words(p) for p in cell.findall("./{*}subList/{*}p")).strip()


def check_table(table, styles, report, where, inventory):
    rows = table.findall("{*}tr")
    if len(rows) < 2:
        report.roles["한 행 제목 띠, 기타"] += 1
        return False
    cell_rows = [row.findall("{*}tc") for row in rows]
    first = cell_rows[0]
    headers = {}
    for col, cell in enumerate(first):
        x = int(attr(child(cell, "cellAddr"), "colAddr", str(col)))
        headers[x] = compact(cell_text(cell))
    explicit = any(cell.get("header") == "1" for cell in first)
    if not explicit and not any(label in HEADER_HINTS for label in headers.values()):
        report.roles["역할 미확정 표"] += 1
        report.record("review", "표 역할 확인", where, "머리글 없는 양식, 배치 표인지 원본 확인")
        return False
    report.roles["자료 표"] += 1
    if not explicit:
        report.record("review", "머리글 지정", where, "첫 행의 표제와 한글의 제목 셀 지정 상태 확인")
    mode = (table.get("pageBreak"), attr(child(table, "pos"), "treatAsChar"))
    if mode == ("NONE", "1"):
        report.roles["한 쪽 배치 설정 표"] += 1
    else:
        report.roles["쪽 나눔 확인 표"] += 1
        report.record("review", "표 쪽 나눔", where,
                      f"pageBreak={mode[0]}, treatAsChar={mode[1]}. 한 쪽을 넘는 원문, 긴 표 예외와 인쇄 결과 확인")
    if table.get("repeatHeader") != "1":
        report.record("review", "제목 줄 반복", where, "긴 표의 반복 머리글 또는 원본 예외 확인")
    edge_types = []
    row_heights = []
    ncols = int(table.get("colCnt", "0"))
    for ri, cells in enumerate(cell_rows):
        heights = set()
        for ci, cell in enumerate(cells):
            x = int(attr(child(cell, "cellAddr"), "colAddr", str(ci)))
            width = int(attr(child(cell, "cellSpan"), "colSpan", "1"))
            header = cell.get("header") == "1"
            pos = f"{where}, {ri+1}행 {x+1}열"
            if ri and not header and attr(child(cell, "cellSpan"), "rowSpan", "1") == "1":
                height = attr(child(cell, "cellSz"), "height")
                if height:
                    heights.add(height)
            if ri == 0 and explicit:
                report.require(header, "첫 행 제목 셀", pos, "첫 행에서 일부 제목 셀 지정이 누락됨")
            if x == 0:
                edge_types.append(styles.edge(cell, "left"))
            if x + width == ncols:
                edge_types.append(styles.edge(cell, "right"))
            for paragraph in cell.findall("./{*}subList/{*}p"):
                text = words(paragraph).strip()
                if not text:
                    continue
                par = styles.paragraphs[paragraph.get("paraPrIDRef")]
                align = None
                if header:
                    align = {"CENTER"}
                elif NUMBER.fullmatch(text):
                    align = {"CENTER", "RIGHT"}
                elif x == 0 and headers.get(x) in LABELS and len(text) <= 24:
                    align = {"CENTER"}
                elif len(text) >= 25 and x > 0 and not text.startswith(("□", "☐")):
                    align = {"JUSTIFY"}
                check_style(report, par, pos, 140, align)
                for run, segment in runs(paragraph):
                    if not segment.strip():
                        continue
                    char = styles.characters[run.get("charPrIDRef")]
                    check_size(report, char, pos, 12)
                    check_face(report, char, pos, "맑은 고딕")
                    if header:
                        report.require(char.bold and zero_tracking(char), "표 머리글 글자", pos,
                                       "머리글은 굵게, 자간 0")
        if heights:
            row_heights.append(heights)
    if row_heights and len(set.union(*row_heights)) > 1:
        report.record("review", "표 본문 행 높이", where,
                      "병합 머리행을 제외한 본문 셀의 지정 높이가 다릅니다. 내용 높이와 원본 예외 확인")
    if any(kind != "NONE" for kind in edge_types):
        report.record("review", "표 좌우 외곽선", where, "원본 양식의 열린 좌우선 또는 테두리 예외 확인")
    key = tuple(tuple(cell_text(cell) for cell in cells) for cells in cell_rows)
    inventory[key].append(((mode, tuple(edge_types)), where))
    return True


def inspect(path):
    report = Report()
    notes, tables = defaultdict(list), defaultdict(list)
    with ZipFile(path) as package:
        styles = Styles(ET.fromstring(package.read("Contents/header.xml")))
        sections = sorted((name for name in package.namelist()
                           if re.fullmatch(r"Contents/section\d+\.xml", name)),
                          key=lambda name: int(re.search(r"\d+", name).group()))
        if not sections:
            raise ValueError("본문 section XML이 없습니다.")
        for section in sections:
            root = ET.fromstring(package.read(section))
            in_toc = has_heading = body_started = False
            for pi, para in enumerate(root.findall("{*}p"), 1):
                text = words(para).strip()
                where = f"{section} 본문 문단 {pi}"
                style = styles.paragraphs[para.get("paraPrIDRef")]
                if para.get("pageBreak") == "1":
                    in_toc = has_heading = False
                if compact(text) in {"목차", "차례"}:
                    in_toc = True
                    continue
                table_nodes = para.findall("./{*}run/{*}tbl")
                if table_nodes:
                    for table in table_nodes:
                        is_data = check_table(table, styles, report, where, tables)
                        if is_data and not has_heading and not in_toc:
                            report.record("review", "표 앞 □ 소제목", where,
                                          "쪽, 항목에서 처음 만난 자료 표 앞의 소제목과 원본 양식 확인")
                        if not is_data and len(table.findall("{*}tr")) == 1:
                            in_toc = has_heading = False
                        # Data tables nested inside a cell have their own styles and header.
                        for nested in table.findall(".//{*}tbl"):
                            check_table(nested, styles, report, where + " 내부 표", tables)
                    continue
                if text.startswith("※"):
                    role = "목차 주석" if in_toc else "본문 주석"
                    check_text_role(para, role, styles, report, where)
                    notes[text].append((note_signature(para, style, styles), where))
                elif text.startswith("□") and text != "□":
                    in_toc, has_heading, body_started = False, True, True
                    check_text_role(para, "□ 소제목", styles, report, where)
                elif not in_toc:
                    match = BODY.match(words(para))
                    if match:
                        check_text_role(para, "표식 본문", styles, report, where, match)
                        body_started = True
                    elif body_started and not text and para.get("pageBreak") != "1":
                        check_blank(para, style, styles, report, where)
    return report, notes, tables


def compare_matches(report, current, prior, is_note):
    for text in current.keys() & prior.keys():
        expected = Counter(signature for signature, location in prior[text])
        unmatched = []
        for signature, location in current[text]:
            if expected[signature]:
                expected[signature] -= 1
                report.roles["기준본 일치 " + ("주석" if is_note else "표")] += 1
            else:
                unmatched.append(location)
        # Extra duplicates are additions. Compare only paired instances present in both files.
        for location in unmatched[:sum(expected.values())]:
            if is_note:
                report.record("error", "기준본 주석 서식 변경", location,
                              f"동일 문구의 글자, 문단 서식 또는 내어쓰기 변경. {text[:65]}")
            else:
                report.record("review", "기준본 표 속성 변경", location,
                              "같은 내용의 표에서 쪽 나눔 또는 좌우 외곽선 변경. 의도한 편집인지 확인")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hwpx", type=Path)
    parser.add_argument("--baseline", type=Path, help="비교할 기존 HWPX")
    parser.add_argument("--json", action="store_true", help="JSON 결과를 표준 출력으로 표시")
    parser.add_argument("--strict", action="store_true", help="확정 위반이 있으면 종료 코드 1")
    args = parser.parse_args()
    try:
        report, notes, tables = inspect(args.hwpx)
        if args.baseline:
            _, old_notes, old_tables = inspect(args.baseline)
            compare_matches(report, notes, old_notes, True)
            compare_matches(report, tables, old_tables, False)
    except (BadZipFile, OSError, ET.ParseError, KeyError, ValueError) as exc:
        failure = {"status": "input_error", "detail": f"HWPX 또는 서식 참조를 읽지 못함. {exc}"}
        print(json.dumps(failure, ensure_ascii=False) if args.json else failure["detail"])
        return 2
    has_roles = any(report.roles[key] for key in
                    ("표식 본문", "□ 소제목", "본문 주석", "목차 주석", "자료 표"))
    if not has_roles:
        report.record("review", "검사 대상 역할 미확인", str(args.hwpx),
                      "이 포맷의 본문, 소제목, 주석, 자료 표를 식별할 수 없어 실제 문서와 대조 필요")
    findings = list(report.groups.values())
    errors = sum(g["count"] for g in findings if g["level"] == "error")
    reviews = sum(g["count"] for g in findings if g["level"] == "review")
    result = {"status": "fail" if errors else "pass" if has_roles else "review", "hwpx": str(args.hwpx),
              "baseline": str(args.baseline) if args.baseline else None,
              "errors": errors, "review_findings": reviews, "roles": dict(report.roles),
              "findings": findings, "examples_per_rule_limit": 4, "limitations": LIMITATIONS}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{args.hwpx.name}  {result['status'].upper()}  위반 {errors}건 / 검토 {reviews}건")
        for group in findings:
            print(f"[{group['level']}] {group['rule']}  {group['count']}건")
            for example in group["examples"]:
                print(f"  {example['location']}  {example['detail']}")
        for note in LIMITATIONS:
            print(f"※ {note}")
    return int(args.strict and errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())
