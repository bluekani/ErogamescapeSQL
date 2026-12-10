"""えろすけにSQLを投げて、結果をCSVに保存する。"""

import argparse
import csv
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

URL = "https://erogamescape.org/~ap2/ero/toukei_kaiseki/sql_for_erogamer_form.php"
HEADERS = {
    "Accept-Language": "ja",
    "Origin": "https://erogamescape.org",
    "Referer": URL,
    "User-Agent": "ErogamescapeSQL (+https://github.com/bluekani/ErogamescapeSQL)",
}


def _parse_rows(html: str) -> list[list[str]]:
    result = BeautifulSoup(html, "html.parser").find(id="query_result")
    if result is None:
        raise RuntimeError("結果が取得できませんでした（ページ構成が変わった可能性）")

    header = result.find(id="query_result_header")
    if header is not None and "エラー" in header.get_text():
        main = result.find(id="query_result_main")
        detail = main.get_text("\n", strip=True) if main is not None else ""
        raise RuntimeError(f"{header.get_text(strip=True)}\n{detail}".strip())

    table = result.find("table")
    if table is None:
        raise RuntimeError("結果テーブルが見つかりませんでした")
    return [
        [cell.get_text(strip=True) for cell in row.find_all(["td", "th"])]
        for row in table.find_all("tr")
    ]


def erosukeSQL(sql_path: str | Path) -> str:
    """SQLファイルを実行し、生成したCSVのパスを返す。失敗時は例外を送出する。"""
    sql_path = Path(sql_path)
    sql = sql_path.read_text(encoding="utf-8-sig")
    response = requests.post(URL, data={"sql": sql}, headers=HEADERS, timeout=60)
    response.raise_for_status()

    rows = _parse_rows(response.text)
    csv_path = sql_path.with_name(f"{sql_path.stem}_result.csv")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    return str(csv_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="えろすけのSQLを実行してCSVに保存する")
    parser.add_argument("sql_path", type=Path, help="実行するSQLファイル")
    args = parser.parse_args(argv)
    if args.sql_path.suffix.lower() != ".sql":
        parser.error("SQLファイルを指定してください（例: python erosukeSQL.py hoge.sql）")

    try:
        csv_path = erosukeSQL(args.sql_path)
    except (OSError, RuntimeError, UnicodeDecodeError, requests.RequestException) as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 1
    print(Path(csv_path).read_text(encoding="utf-8-sig"), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
