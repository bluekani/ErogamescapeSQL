# ErogamescapeSQL

## なにこれ
[ErogameScape -エロゲー批評空間-](https://erogamescape.org)のSQLを実行して結果をCSV形式で保存します

> 本ツールは非公式のものであり、ErogameScapeの運営とは一切関係ありません。運営者様へ本ツールに関する問い合わせをすることはご遠慮ください。

## 導入
Python 3.10以降で動作します  
requestsとBeautiful Soupが必要です
> pip install requests beautifulsoup4

## 使用方法
実行したいsqlファイルを指定して実行すると，同じ場所にファイル名_result.csvが生成されます
> python erosukeSQL.py example/kyouen.sql

こんな使い方も可能です。  

```
from erosukeSQL import erosukeSQL

sql_path = "example/kyouen.sql"
csv_path = erosukeSQL(sql_path) #実行
```

失敗した場合は例外（`RuntimeError`など）を送出します  
エラー時にはCSVは生成されません

## SQLファイル
UTF-8（BOM有無どちらでも可）で保存したものを使用してください。

## テスト
ネットワークを使わないテスト
> python -m unittest

## 注意
本プログラムを使用してもしなくとも，サーバーに過剰なアクセスを行い負荷を掛ける行為は絶対におやめ下さい．

## お問い合わせ先
<https://www.brighter-than-dawning.blue/about/>
