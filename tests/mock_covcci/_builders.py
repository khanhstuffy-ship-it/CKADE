"""Tiện ích dựng HTML hồ sơ COVCCI GIẢ theo ĐÚNG cấu trúc trang thật (Gen 8).

Trang thật (/quan-ly-ho-so/mn/co/Type/Info) chạy DNN/ASP.NET + Ext.Net:
  * Mỗi field đơn được render thành <input id="...<Suffix>-inputEl"> (hoặc
    <textarea ...-inputEl> với ô nhiều dòng). Tiền tố id (dnn_ctr511_...,
    ctl48...) đổi theo tài khoản nên ta khớp theo HẬU TỐ.
  * Dữ liệu các lưới (danh bạ nhân sự) KHÔNG nằm ở DOM khi tab chưa mở, mà nằm
    trong Ext store `proxy:{data:[...]}`, đọc qua runtime window.Ext.

Module này CHỈ dựng selector + dữ liệu BỊA cho mô phỏng/kiểm thử; không chứa
bất kỳ giá trị thật nào. Dùng chung cho cả server giả lập lẫn ma trận biến thể
để hai nơi không bao giờ lệch cấu trúc.
"""
from __future__ import annotations

import html
import json


def esc(v: object) -> str:
    return html.escape(str(v if v is not None else ""))


def field_input(suffix: str, value: str, prefix: str = "", textarea: bool = False) -> str:
    """Một field đơn kiểu Ext.Net: id kết thúc bằng '<suffix>-inputEl'.

    `prefix` mô phỏng tiền tố module đổi theo tài khoản (để chắc chắn bộ đọc
    khớp theo hậu tố, không phụ thuộc tiền tố).
    """
    eid = esc(f"{prefix}{suffix}-inputEl")
    if textarea:
        return f'<textarea id="{eid}">{esc(value)}</textarea>'
    return f'<input id="{eid}" value="{esc(value)}"/>'


def ext_store_script(stores: list[dict]) -> str:
    """Nhúng stub `window.Ext` mô phỏng Ext store thật (ComponentQuery + StoreManager).

    stores: mỗi phần tử {storeId, title, rows:[{field:value,...}], grid?:bool}.
      * grid=False → store CHỈ xuất hiện trong StoreManager (mô phỏng lưới ở tab
        chưa render) để kiểm tra đường đọc qua StoreManager.
    Stub tái hiện đúng API mà src/scrape.py dùng:
      Ext.ComponentQuery.query('grid') -> [grid]; grid.up('fieldset').title;
      grid.getStore().storeId; store.each(fn) gọi fn({data: record});
      Ext.data.StoreManager.items -> [store].
    """
    payload = json.dumps(stores, ensure_ascii=False)
    return (
        "<script>\n"
        f"window.__CKADE_STORES__ = {payload};\n"
        "window.Ext = (function(){\n"
        "  var defs = window.__CKADE_STORES__;\n"
        "  function mkStore(d){ return { storeId: d.storeId,\n"
        "    each: function(fn){ (d.rows||[]).forEach(function(r){ fn({data: r}); }); } }; }\n"
        "  var stores = defs.map(mkStore);\n"
        "  var grids = [];\n"
        "  defs.forEach(function(d,i){ if (d.grid !== false){\n"
        "    grids.push({ getStore: function(){ return stores[i]; },\n"
        "      up: function(sel){ return { title: d.title || '' }; } });\n"
        "  }});\n"
        "  return { ComponentQuery: { query: function(s){ return s==='grid' ? grids : []; } },\n"
        "    data: { StoreManager: { items: stores } } };\n"
        "})();\n"
        "</script>"
    )
