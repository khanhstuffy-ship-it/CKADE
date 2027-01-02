"""Report viewer HTML — 1 file standalone, offline, KHÔNG CDN, free.

Dữ liệu (từ build_report_dict) được nhúng thẳng vào 1 khối
<script type="application/json"> nên mở bằng cách double-click là xem được,
không cần server, không cần Excel. Dùng để gửi sếp/đồng nghiệp tra cứu nhanh:
dashboard + tìm kiếm + lọc theo trạng thái, nhóm cột PIC C/O tô nổi bật.

Bảng được dựng bằng DOM (textContent) nên an toàn với ký tự đặc biệt trong dữ
liệu thật (không chèn HTML thô). File này chỉ lo TRÌNH BÀY — schema lấy từ
src/excel.build_report_dict (bám hợp đồng CompanyProfile/Contact).
"""
from __future__ import annotations

import json
from pathlib import Path

from src.excel import AUTHORIZATION_NOTE, build_report_dict
from src.scrape import CompanyProfile
from src.utils import get_logger

logger = get_logger(__name__)

# Token để nhúng JSON; thay bằng payload đã escape "<" -> "\u003c" cho an toàn.
_DATA_TOKEN = "/*__REPORT_DATA__*/"
_NOTE_TOKEN = "__AUTHORIZATION_NOTE__"

_TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Báo cáo thu thập dữ liệu C/O — VCCI</title>
<style>
  :root{
    --blue:#1F4E78; --blue-d:#163a5a; --pic:#C55A11; --ink:#1f2933; --muted:#64748b;
    --ok:#2e7d32; --ok-bg:#E2EFDA; --fail:#b3261e; --fail-bg:#FCE4E4;
    --err:#8a6d00; --err-bg:#FFF2CC; --line:#e2e8f0; --card:#fff; --bg:#f1f5f9;
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:system-ui,"Segoe UI",Roboto,Arial,sans-serif;color:var(--ink);background:var(--bg);font-size:14px}
  header{background:var(--blue);color:#fff;padding:18px 24px}
  header h1{margin:0;font-size:19px;letter-spacing:.3px}
  header .sub{opacity:.85;font-size:12px;margin-top:4px}
  main{max-width:1200px;margin:0 auto;padding:20px}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:8px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
  .card .lbl{font-size:12px;color:var(--muted);margin-bottom:6px}
  .card .val{font-size:26px;font-weight:700;line-height:1}
  .card .pct{font-size:12px;color:var(--muted);margin-top:4px}
  .card.ok{background:var(--ok-bg)} .card.ok .val{color:var(--ok)}
  .card.fail{background:var(--fail-bg)} .card.fail .val{color:var(--fail)}
  .card.err{background:var(--err-bg)} .card.err .val{color:var(--err)}
  .bar{display:flex;height:14px;border-radius:7px;overflow:hidden;margin:14px 0 4px;border:1px solid var(--line)}
  .bar i{display:block} .bar .s-ok{background:#70ad47} .bar .s-fail{background:#e06666} .bar .s-err{background:#ffd54a}
  .bar-legend{font-size:12px;color:var(--muted);display:flex;gap:16px;flex-wrap:wrap}
  .bar-legend b{font-weight:600}
  .tabs{display:flex;gap:8px;margin:18px 0 10px}
  .tab{border:1px solid var(--line);background:#fff;padding:8px 14px;border-radius:8px;cursor:pointer;font-size:13px}
  .tab.active{background:var(--blue);color:#fff;border-color:var(--blue)}
  .toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:10px}
  .toolbar input,.toolbar select{padding:8px 10px;border:1px solid var(--line);border-radius:8px;font-size:13px;background:#fff}
  .toolbar input{flex:1;min-width:200px}
  .count{color:var(--muted);font-size:12px;margin-left:auto}
  .tablewrap{background:#fff;border:1px solid var(--line);border-radius:10px;overflow:auto;max-height:70vh}
  table{border-collapse:collapse;width:100%;font-size:13px}
  th,td{padding:8px 10px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
  thead th{position:sticky;top:0;background:var(--blue);color:#fff;font-weight:600;z-index:1;white-space:nowrap}
  th.pic,td.pic{background:#fdf1e8}
  thead th.pic{background:var(--pic)}
  tbody tr:nth-child(even){background:#f8fafc}
  tbody tr.fail{background:var(--fail-bg)} tbody tr.err{background:var(--err-bg)}
  .badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
  .badge.ok{background:var(--ok-bg);color:var(--ok)} .badge.fail{background:var(--fail-bg);color:var(--fail)} .badge.err{background:var(--err-bg);color:var(--err)}
  .hidden{display:none}
  footer{color:var(--muted);font-size:11px;text-align:center;padding:16px}
  .empty{padding:24px;text-align:center;color:var(--muted)}
  .note{background:var(--err-bg);border:1px solid #f0d58a;color:#7a5d00;border-radius:10px;padding:12px 14px;margin:14px 0 4px;font-size:12.5px;line-height:1.55}
  .note b{color:#8a6d00}
</style>
</head>
<body>
<header>
  <h1>Báo cáo thu thập dữ liệu C/O — VCCI</h1>
  <div class="sub" id="genAt"></div>
</header>
<main>
  <section class="cards" id="cards"></section>
  <div class="bar" id="bar"></div>
  <div class="bar-legend" id="legend"></div>

  <div class="note"><b>⚖</b>&nbsp; __AUTHORIZATION_NOTE__</div>

  <div class="tabs">
    <button class="tab active" data-view="companies" id="tabCompanies"></button>
    <button class="tab" data-view="contacts" id="tabContacts"></button>
  </div>
  <div class="toolbar">
    <input type="search" id="q" placeholder="Tìm (tên, MST, email, SĐT, người phụ trách)…" autocomplete="off">
    <select id="statusFilter">
      <option value="">Tất cả trạng thái</option>
      <option value="ok">Còn hạn</option>
      <option value="login_fail">Hết hạn</option>
      <option value="scrape_error">Lỗi lấy hồ sơ</option>
    </select>
    <span class="count" id="count"></span>
  </div>
  <div class="tablewrap"><table id="tbl"><thead id="thead"></thead><tbody id="tbody"></tbody></table></div>
  <div class="empty hidden" id="empty">Không có dòng nào khớp.</div>
</main>
<footer>CKADE · báo cáo offline, dữ liệu nhúng sẵn — không cần mạng.</footer>

<script type="application/json" id="report-data">/*__REPORT_DATA__*/</script>
<script>
(function(){
  "use strict";
  var DATA = JSON.parse(document.getElementById("report-data").textContent);
  var S = DATA.summary || {};
  var STATUS_BADGE = {ok:"ok", login_fail:"fail", scrape_error:"err"};

  document.getElementById("genAt").textContent = "Tạo lúc: " + (DATA.generated_at || "");

  // --- Cards ---
  var cards = [
    {lbl:"Số công ty (MST)", val:S.total_companies, cls:""},
    {lbl:"Còn hạn", val:S.con_han, pct:S.con_han_pct, cls:"ok"},
    {lbl:"Hết hạn", val:S.het_han, cls:"fail"},
    {lbl:"Lỗi lấy hồ sơ", val:S.loi, cls:"err"},
    {lbl:"Tổng PIC", val:S.total_pic, cls:""},
    {lbl:"TB PIC / công ty còn hạn", val:S.avg_pic_per_con_han, cls:""},
    {lbl:"Có cảnh báo (self-check)", val:S.n_warnings, cls:"err"}
  ];
  var cw = document.getElementById("cards");
  cards.forEach(function(c){
    var d = document.createElement("div"); d.className = "card " + c.cls;
    var l = document.createElement("div"); l.className="lbl"; l.textContent=c.lbl;
    var v = document.createElement("div"); v.className="val"; v.textContent = (c.val==null?"—":c.val);
    d.appendChild(l); d.appendChild(v);
    if(c.pct!=null){ var p=document.createElement("div"); p.className="pct"; p.textContent=c.pct+"%"; d.appendChild(p); }
    cw.appendChild(d);
  });

  // --- Status bar ---
  var total = S.total_companies || 0;
  function seg(n, cls){ var i=document.createElement("i"); i.className=cls; i.style.width=(total? (n/total*100):0)+"%"; return i; }
  var bar = document.getElementById("bar");
  bar.appendChild(seg(S.con_han||0,"s-ok"));
  bar.appendChild(seg(S.het_han||0,"s-fail"));
  bar.appendChild(seg(S.loi||0,"s-err"));
  document.getElementById("legend").innerHTML =
    '<span><b style="color:#2e7d32">\u25A0</b> Còn hạn: '+(S.con_han||0)+'</span>'+
    '<span><b style="color:#b3261e">\u25A0</b> Hết hạn: '+(S.het_han||0)+'</span>'+
    '<span><b style="color:#8a6d00">\u25A0</b> Lỗi: '+(S.loi||0)+'</span>';

  // --- Tables ---
  var companies = DATA.companies || [];
  var contacts = DATA.contacts || [];
  document.getElementById("tabCompanies").textContent = "Tổng hợp công ty ("+companies.length+")";
  document.getElementById("tabContacts").textContent = "Danh bạ PIC ("+contacts.length+")";

  var COMPANY_COLS = [
    {k:"mst",h:"MST"},{k:"company_name_vi",h:"Tên tiếng Việt"},{k:"address",h:"Địa chỉ"},
    {k:"phone",h:"SĐT"},{k:"email",h:"Email"},
    {k:"co_name",h:"Người phụ trách C/O",pic:1},{k:"co_phone",h:"SĐT C/O",pic:1},{k:"co_email",h:"Email C/O",pic:1},
    {k:"business_lines",h:"Ngành nghề KD"},{k:"__status",h:"Trạng thái"},{k:"__warn",h:"Cảnh báo"}
  ];
  var CONTACT_COLS = [
    {k:"mst",h:"MST"},{k:"company",h:"Tên công ty"},{k:"role",h:"Chức vụ/Phòng"},
    {k:"name",h:"Họ và tên"},{k:"phone",h:"Điện thoại"},{k:"email",h:"Email"},{k:"source",h:"Nguồn"}
  ];

  var view = "companies";
  var thead=document.getElementById("thead"), tbody=document.getElementById("tbody");
  var empty=document.getElementById("empty"), countEl=document.getElementById("count");
  var statusSel=document.getElementById("statusFilter");

  function renderHead(cols){
    thead.innerHTML="";
    var tr=document.createElement("tr");
    cols.forEach(function(c){ var th=document.createElement("th"); th.textContent=c.h; if(c.pic) th.className="pic"; tr.appendChild(th); });
    thead.appendChild(tr);
  }

  function rowsFor(){
    var q=document.getElementById("q").value.trim().toLowerCase();
    var sf=statusSel.value;
    if(view==="companies"){
      return companies.filter(function(r){
        if(sf && r.status!==sf) return false;
        if(!q) return true;
        return [r.mst,r.company_name_vi,r.address,r.phone,r.email,r.co_name,r.co_phone,r.co_email,r.business_lines]
          .some(function(v){return (v||"").toString().toLowerCase().indexOf(q)>=0;});
      });
    }
    return contacts.filter(function(r){
      if(!q) return true;
      return [r.mst,r.company,r.role,r.name,r.phone,r.email]
        .some(function(v){return (v||"").toString().toLowerCase().indexOf(q)>=0;});
    });
  }

  function render(){
    var cols = view==="companies"?COMPANY_COLS:CONTACT_COLS;
    renderHead(cols);
    tbody.innerHTML="";
    var rows=rowsFor();
    statusSel.classList.toggle("hidden", view!=="companies");
    rows.forEach(function(r){
      var tr=document.createElement("tr");
      if(view==="companies"){ var b=STATUS_BADGE[r.status]; if(b==="fail")tr.className="fail"; else if(b==="err")tr.className="err"; }
      cols.forEach(function(c){
        var td=document.createElement("td"); if(c.pic) td.className="pic";
        if(c.k==="__status"){
          var b=STATUS_BADGE[r.status]||"ok";
          var span=document.createElement("span"); span.className="badge "+b; span.textContent=r.status_label||r.status||"";
          td.appendChild(span);
        } else if(c.k==="__warn"){
          var w=(r.warnings&&r.warnings.length)?r.warnings.join(" • "):"";
          td.textContent=w;
          if(w){ td.style.background="#FFF2CC"; td.style.color="#8a6d00"; td.style.fontWeight="600"; }
        } else { td.textContent=(r[c.k]==null?"":r[c.k]); }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    empty.classList.toggle("hidden", rows.length>0);
    countEl.textContent = rows.length + " dòng";
  }

  document.getElementById("q").addEventListener("input", render);
  statusSel.addEventListener("change", render);
  Array.prototype.forEach.call(document.querySelectorAll(".tab"), function(t){
    t.addEventListener("click", function(){
      Array.prototype.forEach.call(document.querySelectorAll(".tab"), function(x){x.classList.remove("active");});
      t.classList.add("active"); view=t.getAttribute("data-view"); render();
    });
  });
  render();
})();
</script>
</body>
</html>"""


def render_html_report(profiles: list[CompanyProfile]) -> str:
    """Trả về chuỗi HTML standalone đã nhúng dữ liệu."""
    data = build_report_dict(profiles)
    # escape "<" để payload không thể đóng thẻ </script>; "\u003c" là JSON hợp lệ.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    note = (AUTHORIZATION_NOTE.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return _TEMPLATE.replace(_DATA_TOKEN, payload).replace(_NOTE_TOKEN, note)


def write_html_report(profiles: list[CompanyProfile], output_path: Path) -> None:
    """Ghi report viewer HTML standalone (offline) ra file."""
    html = render_html_report(profiles)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    logger.info("Đã ghi report viewer HTML (%d công ty) vào %s", len(profiles), output_path)
