# ラベル屋さん™ ALYM 自動生成ツール

LibreOffice Calcで開いた住所録から、表示中の行だけをラベル屋さん™用の `.alym` ファイルへ出力します。WindowsとmacOSに対応しています。

## できること

- 1行目を見出しとして除外する
- 2行目以降の、フィルター後に表示されている行だけを出力する
- 完全に空の行を除外する
- A〜Q列のデータを使用する
- 元の `.xlsx` と同じフォルダに `labels_YYYYMMDD_HHMMSS.alym` を作成する
- 作成後、OSに関連付けられたアプリで `.alym` を開く

## 使う前の準備

住所録は、あらかじめ `.xlsx` 形式で保存してください。未保存のファイルからは出力できません。

動作確認には `sample/sample.xlsx` を使用できます。住所・会社名・部署名・氏名はダミーデータです。

ラベル屋さん™の公式サイト: https://www.labelyasan.com/

ラベル屋さん™のテンプレートは、A-one 28947／A4・24面レイアウトを使用しています。

## インストール

LibreOfficeを完全に終了してから、使用するOSに合わせて実行してください。

| OS | 実行するファイル |
| --- | --- |
| Windows | `install_windows.bat` をダブルクリック |
| macOS | `install.command` をダブルクリック |

インストール後はLibreOfficeを再起動してください。

## 出力手順

1. 住所録の `.xlsx` をLibreOffice Calcで開きます。
2. 1行目を見出しにしたまま、オートフィルターで出力したい行だけを表示します。
3. `[ツール] → [マクロ] → [マクロの管理] → [Python]` を開きます。
4. `My Macros → label_yasan_macro.py → create_label_yasan_alym` を選び、実行します。
5. `.xlsx` と同じフォルダに `labels_YYYYMMDD_HHMMSS.alym` が作成されます。

Windowsで `.alym` が開かない場合は、Windowsの「プログラムから開く」からラベル屋さん™を既定アプリに設定してください。

## ツールバーボタンに登録する

一度登録すると、以後はマクロ選択画面を開かず、Calcのツールバーを1クリックするだけで出力できます。

1. Calcで `[ツール] → [カスタマイズ] → [ツールバー]` を開きます。
2. 対象を `LibreOffice Calc`、ツールバーを `標準` にします。
3. `[追加]` から `マクロ → My Macros → label_yasan_macro.py → create_label_yasan_alym` を追加します。
4. 一覧で追加した項目を選び、`[変更] → [名前を変更]` で `ラベル屋さん™` と入力します。
5. `[OK]` で保存します。

## トラブルシューティング

出力されない場合は、次を確認してください。

- Calcファイルが `.xlsx` として保存済みであること
- 2行目以降に、フィルターで表示されているデータ行があること
- LibreOfficeを再起動してからマクロを実行していること
- Windowsでは `install_windows.bat`、macOSでは `install.command` を実行していること

エラーの詳細は、次のログに記録されます。

`label_yasan_macro.log`（OSの一時フォルダ内）
