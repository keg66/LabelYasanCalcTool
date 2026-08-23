# -*- coding: utf-8 -*-
from pathlib import Path
from datetime import datetime
import json
import os
import subprocess
import sys
import tempfile
import traceback
import zipfile

TEMPLATE_NAME = "label_template.alym"
DEBUG_LOG_NAME = "label_yasan_macro.log"


def _debug_log(message):
    """Leave an inspectable trace because LibreOffice hides Python stderr."""
    try:
        path = Path(tempfile.gettempdir()) / DEBUG_LOG_NAME
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with path.open("a", encoding="utf-8") as log:
            log.write(f"[{stamp}] {message}\n")
        return path
    except Exception:
        return None


def _script_directory():
    """Return the folder containing this macro on every LibreOffice build.

    LibreOffice for Windows currently supplies ``__file__`` as
    ``file:\\C:\\...``.  That is neither a valid file URL nor a Windows path,
    so ``Path(__file__).resolve()`` raises WinError 123.
    """
    script_file = str(globals().get("__file__", ""))
    if not script_file:
        raise RuntimeError("マクロファイルの保存場所を取得できません。")

    if script_file.lower().startswith("file:"):
        try:
            # Standard LibreOffice URLs (for example macOS's
            # file:///Users/...) must retain their leading slash.
            import uno
            return Path(uno.fileUrlToSystemPath(script_file)).parent
        except Exception:
            # LibreOffice for Windows can instead return file:\\C:\\..., a
            # malformed URL which uno.fileUrlToSystemPath cannot parse.
            script_file = script_file[5:].lstrip("/\\")

    return Path(script_file).parent


def _message(doc, title, message, error=False):
    """Show a dialog from LibreOffice's UI process.

    Obtaining the toolkit from a window is unreliable in recent Windows
    builds of LibreOffice.  If that failed, the former implementation only
    wrote the exception to LibreOffice's invisible stderr stream, making a
    failed macro appear to do nothing.
    """
    try:
        context = XSCRIPTCONTEXT.getComponentContext()
        service_manager = context.getServiceManager()
        toolkit = service_manager.createInstanceWithContext(
            "com.sun.star.awt.Toolkit", context
        )
        if doc is None:
            doc = XSCRIPTCONTEXT.getDesktop().getCurrentComponent()
        parent = doc.CurrentController.Frame.ContainerWindow
        # Avoid importing ``com.sun.star``: it is unavailable in some bundled
        # Windows Python runtimes.  These are the UNO enum values for
        # ERRORBOX and INFOBOX respectively.
        box_type = 3 if error else 1
        box = toolkit.createMessageBox(
            parent,
            box_type,
            1,  # com.sun.star.awt.MessageBoxButtons.BUTTONS_OK
            title,
            message,
        )
        box.execute()
    except Exception as exc:
        _debug_log(f"Message box failed: {exc!r}; {title}: {message}")
        print(f"{title}: {message}", file=sys.stderr)


def _document_path(doc):
    url = getattr(doc, "URL", "")
    if not url:
        raise RuntimeError("先に .xlsx ファイルを保存してください。")
    try:
        import uno
        return Path(uno.fileUrlToSystemPath(url))
    except Exception as exc:
        raise RuntimeError(f"ファイルの保存場所を取得できません: {exc}")


def _load_template(template_path):
    with zipfile.ZipFile(template_path, "r") as zf:
        raw = zf.read("document/document.data")
        return json.loads(raw.decode("utf-8"))


def _cell_text(cell):
    try:
        return cell.String or ""
    except Exception:
        return ""


def _visible_rows_from_sheet(sheet, column_count):
    cursor = sheet.createCursor()
    cursor.gotoEndOfUsedArea(True)
    end_row = cursor.RangeAddress.EndRow

    result = []
    for row_index in range(1, end_row + 1):
        row_obj = sheet.Rows.getByIndex(row_index)
        if not row_obj.IsVisible:
            continue

        values = [
            _cell_text(sheet.getCellByPosition(col_index, row_index))
            for col_index in range(column_count)
        ]

        if any(v != "" for v in values):
            result.append(values)

    return result


def _walk_layers(layers):
    for layer in layers:
        yield layer
        if layer.get("layerType") == "group":
            yield from _walk_layers(layer.get("layers", []))


def _update_first_row_preview(data, first_row):
    insertion = data["insertionData"]
    id_to_col = {}

    for i, col in enumerate(insertion.get("columnDataArray", [])):
        insertion_id = col.get("insertionId", "")
        if insertion_id:
            id_to_col[insertion_id] = i

    for page in data.get("pageList", []):
        for surface in page.get("surfaces", []):
            for design in surface.get("designMap", {}).values():
                root = design.get("layer", {})
                for layer in _walk_layers(root.get("layers", [])):
                    insertion_id = layer.get("insertionId", "")
                    if insertion_id in id_to_col:
                        col_index = id_to_col[insertion_id]
                        layer["text"] = (
                            first_row[col_index]
                            if col_index < len(first_row)
                            else ""
                        )


def build_alym(template_path, output_path, rows):
    template_path = Path(template_path)
    output_path = Path(output_path)

    with zipfile.ZipFile(template_path, "r") as src:
        data = json.loads(
            src.read("document/document.data").decode("utf-8")
        )

        insertion = data.get("insertionData")
        if not insertion:
            raise RuntimeError("テンプレートALYMに差し込みデータ設定がありません。")

        column_count = len(insertion.get("columnDataArray", []))
        if column_count <= 0:
            raise RuntimeError("テンプレートALYMの列定義を取得できません。")

        normalized_rows = []
        for row in rows:
            row = list(row[:column_count])
            if len(row) < column_count:
                row.extend([""] * (column_count - len(row)))
            normalized_rows.append(row)

        if not normalized_rows:
            raise RuntimeError("表示されているデータ行がありません。")

        insertion["startRow"] = 0
        insertion["endRow"] = len(normalized_rows) - 1
        insertion["offset"] = 0
        insertion["printCount"] = 1
        insertion["rowDataArray"] = [
            {
                "isPrint": True,
                "printCount": 1,
                "cellDataArray": [
                    {"type": 0, "content": value}
                    for value in row
                ],
            }
            for row in normalized_rows
        ]

        data["useInsertion"] = True
        data["openedFileName"] = output_path.name
        _update_first_row_preview(data, normalized_rows[0])

        new_document_data = json.dumps(
            data,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(
            output_path, "w", compression=zipfile.ZIP_DEFLATED
        ) as dst:
            for info in src.infolist():
                if info.filename == "document/document.data":
                    new_info = zipfile.ZipInfo(
                        info.filename,
                        date_time=info.date_time,
                    )
                    new_info.compress_type = zipfile.ZIP_DEFLATED
                    new_info.external_attr = info.external_attr
                    dst.writestr(new_info, new_document_data)
                else:
                    dst.writestr(info, src.read(info.filename))

    return output_path


def create_label_yasan_alym(*args):
    doc = None
    try:
        _debug_log("Macro started")
        doc = XSCRIPTCONTEXT.getDocument()
        if not hasattr(doc, "Sheets"):
            raise RuntimeError(
                "Calcのスプレッドシートを開いてから実行してください。"
            )

        document_path = _document_path(doc)
        output_dir = document_path.parent
        _debug_log(f"Input document: {document_path}")

        template_path = _script_directory() / TEMPLATE_NAME
        _debug_log(f"Template path: {template_path}")
        if not template_path.exists():
            raise RuntimeError(
                f"テンプレートが見つかりません:\n{template_path}"
            )

        template_data = _load_template(template_path)
        column_count = len(
            template_data["insertionData"]["columnDataArray"]
        )

        sheet = doc.CurrentController.ActiveSheet
        rows = _visible_rows_from_sheet(sheet, column_count)
        _debug_log(f"Visible data rows: {len(rows)}")

        if not rows:
            raise RuntimeError(
                "2行目以降に表示されているデータ行がありません。\n"
                "フィルター条件を確認してください。"
            )

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = output_dir / f"labels_{stamp}.alym"

        build_alym(template_path, output_path, rows)
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise RuntimeError("ALYMファイルの書き込みに失敗しました。")
        _debug_log(f"Output created: {output_path}")

        # 生成したALYMをOSの既定アプリで開く
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(output_path)])
            elif sys.platform.startswith("win"):
                import os
                os.startfile(str(output_path))
            elif sys.platform.startswith("linux"):
                subprocess.Popen(["xdg-open", str(output_path)])
        except Exception:
            pass

        _message(
            doc,
            "ラベル屋さん™",
            f"{len(rows)}件のラベルデータを作成しました。\n\n{output_path}",
        )

    except Exception as exc:
        log_path = _debug_log(traceback.format_exc())
        details = str(exc)
        if log_path:
            details += f"\n\n詳細ログ: {log_path}"
        _message(
            doc,
            "ラベル屋さん™ - エラー",
            details,
            error=True,
        )


g_exportedScripts = (create_label_yasan_alym,)
