import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import erosukeSQL as module

OK_HTML = """
<div id="query_result">
  <div id="query_result_header">2件</div>
  <table>
    <tr><th>ゲーム名</th><th>中央値</th></tr>
    <tr><td>はぴねす!</td><td>75</td></tr>
  </table>
</div>
"""

ERROR_HTML = """
<div id="query_result">
  <div id="query_result_header">エラー</div>
  <div id="query_result_main">syntax error</div>
</div>
"""


class ErosukeSQLTest(unittest.TestCase):
    def run_sql(self, html: str) -> tuple[list[list[str]], Mock]:
        """指定したHTMLを返すモックでSQLを実行し、CSVの内容とリクエストを返す。"""
        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "kyouen.sql"
            sql_path.write_text("SELECT 1;", encoding="utf-8")
            response = Mock(text=html)
            with patch.object(module.requests, "post", return_value=response) as post:
                csv_path = module.erosukeSQL(sql_path)
            with open(csv_path, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.reader(f))
            self.assertEqual(Path(csv_path).name, "kyouen_result.csv")
            return rows, post

    def test_success_writes_csv_and_uses_new_domain(self):
        """成功時にCSVが正しく書き出され、新しいドメインへ送信されることを確認する。"""
        rows, post = self.run_sql(OK_HTML)
        self.assertEqual(rows, [["ゲーム名", "中央値"], ["はぴねす!", "75"]])
        url = post.call_args.args[0]
        self.assertTrue(url.startswith("https://erogamescape.org/"))
        self.assertEqual(post.call_args.kwargs["data"], {"sql": "SELECT 1;"})
        self.assertIn("headers", post.call_args.kwargs)
        self.assertNotIn("params", post.call_args.kwargs)

    def test_server_error_raises(self):
        """サーバーがエラーを返した場合にRuntimeErrorが送出されることを確認する。"""
        with self.assertRaisesRegex(RuntimeError, "syntax error"):
            self.run_sql(ERROR_HTML)

    def test_server_error_does_not_create_csv(self):
        """サーバーエラー時に空のCSVが残らないことを確認する。"""
        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "kyouen.sql"
            sql_path.write_text("SELECT 1;", encoding="utf-8")
            response = Mock(text=ERROR_HTML)
            with patch.object(module.requests, "post", return_value=response):
                with self.assertRaises(RuntimeError):
                    module.erosukeSQL(sql_path)
            self.assertFalse(sql_path.with_name("kyouen_result.csv").exists())

    def test_missing_result_raises(self):
        """結果が見つからないHTMLの場合にRuntimeErrorが送出されることを確認する。"""
        with self.assertRaises(RuntimeError):
            module._parse_rows("<html></html>")


class ErosukeSQLRequestTest(unittest.TestCase):
    def setUp(self):
        """リクエストを記録するためのモックを準備する。"""
        self.response = Mock(text=OK_HTML)
        self.post = patch.object(module.requests, "post", return_value=self.response)
        self.mock_post = self.post.start()
        self.addCleanup(self.post.stop)

    def test_headers_are_sent_as_headers_not_query_params(self):
        """ヘッダーがクエリ文字列ではなくHTTPヘッダーとして送られることを確認する。"""
        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "kyouen.sql"
            sql_path.write_text("SELECT 1;", encoding="utf-8")
            module.erosukeSQL(sql_path)

        self.assertEqual(self.mock_post.call_args.kwargs["headers"], module.HEADERS)
        self.assertNotIn("params", self.mock_post.call_args.kwargs)

    def test_bom_prefixed_sql_is_accepted(self):
        """BOM付きUTF-8のSQLファイルからBOMを除いて送信されることを確認する。"""
        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "kyouen.sql"
            sql_path.write_text("SELECT 1;", encoding="utf-8-sig")
            module.erosukeSQL(sql_path)

        self.assertEqual(self.mock_post.call_args.kwargs["data"], {"sql": "SELECT 1;"})

    def test_http_error_status_raises(self):
        """HTTPエラーステータスの場合に例外が送出されることを確認する。"""
        self.response.raise_for_status.side_effect = module.requests.HTTPError("500")
        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "kyouen.sql"
            sql_path.write_text("SELECT 1;", encoding="utf-8")
            with self.assertRaises(module.requests.HTTPError):
                module.erosukeSQL(sql_path)


class ErosukeSQLPathTest(unittest.TestCase):
    def test_result_path_replaces_only_the_suffix(self):
        """拡張子だけが置換され、元のSQLと同じ場所にCSVが保存されることを確認する。"""
        with tempfile.TemporaryDirectory() as tmp:
            sql_dir = Path(tmp) / "a.sql"
            sql_dir.mkdir()
            sql_path = sql_dir / "kyouen.sql"
            sql_path.write_text("SELECT 1;", encoding="utf-8")
            response = Mock(text=OK_HTML)
            with patch.object(module.requests, "post", return_value=response):
                csv_path = Path(module.erosukeSQL(sql_path))
            self.assertEqual(csv_path, sql_dir / "kyouen_result.csv")


class ErosukeSQLParseTest(unittest.TestCase):
    def test_cell_text_is_stripped(self):
        """表のセルから前後の空白が取り除かれることを確認する。"""
        html = """
        <div id="query_result">
          <div id="query_result_header">1件</div>
          <table>
            <tr><th>  名前  </th></tr>
            <tr><td>
              値
            </td></tr>
          </table>
        </div>
        """
        self.assertEqual(module._parse_rows(html), [["名前"], ["値"]])


# リリース前にはサーバーへ負荷をかけないよう、以下のクラスはコメントアウトする。
# サイトの注意書き（10秒以上かかるSQLは中断される）を確認するテスト。
# class ErosukeSQLHeavyQueryTest(unittest.TestCase):
#     def test_heavy_query_is_aborted_by_server(self):
#         """10秒以上かかるSQLがサーバー側で中断されることを確認する。"""
#         sql = """
#         SELECT COUNT(*)
#         FROM gamelist g1
#         CROSS JOIN gamelist g2
#         CROSS JOIN gamelist g3;
#         """
#         with tempfile.TemporaryDirectory() as tmp:
#             sql_path = Path(tmp) / "heavy.sql"
#             sql_path.write_text(sql, encoding="utf-8")
#             with self.assertRaises(RuntimeError) as ctx:
#                 module.erosukeSQL(sql_path)
#         self.assertIn("実行コストが150000を超えています", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
