import json, os, sqlite3, time
from flask import Flask, request, jsonify, Response, render_template_string
import assistant

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20_000
hits = []  # demo-wide limit to protect your API bill

def db():
    database_path = os.getenv("INBOX_DB_PATH", "inbox.db")
    directory = os.path.dirname(database_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    c = sqlite3.connect(database_path)
    c.execute("create table if not exists inbox(at text default current_timestamp, name, phone, message)")
    return c

FAVICON = (
    '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,'
    '%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 40 40%27%3E'
    '%3Crect width=%2740%27 height=%2740%27 rx=%2712%27 fill=%27%23246b59%27/%3E'
    '%3Cg transform=%27translate(8 8)%27 fill=%27none%27 stroke=%27%23fff%27 stroke-width=%271.8%27 stroke-linejoin=%27round%27 stroke-linecap=%27round%27%3E'
    '%3Cpath d=%27M5 8.5c0-2 1.4-3.5 3.5-3.5 1.5 0 2.4.8 3.5.8s2-.8 3.5-.8C17.6 5 19 6.5 19 8.5c0 3.2-2.1 9.5-4.1 9.5-1.6 0-1.2-4.7-2.9-4.7S10.7 18 9.1 18C7.1 18 5 11.7 5 8.5Z%27/%3E'
    '%3Cpath d=%27M8.2 9.5c.7-1 1.7-1.2 2.5-.7M15.8 9.5c-.7-1-1.7-1.2-2.5-.7%27/%3E'
    '%3C/g%3E%3C/svg%3E">'
)
TOOTH_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true">'
    '<path d="M5 8.5c0-2 1.4-3.5 3.5-3.5 1.5 0 2.4.8 3.5.8s2-.8 3.5-.8C17.6 5 19 6.5 19 8.5c0 3.2-2.1 9.5-4.1 9.5-1.6 0-1.2-4.7-2.9-4.7S10.7 18 9.1 18C7.1 18 5 11.7 5 8.5Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>'
    '<path d="M8.2 9.5c.7-1 1.7-1.2 2.5-.7M15.8 9.5c-.7-1-1.7-1.2-2.5-.7" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'
    '</svg>'
)
BRAND_HTML = f'<a class="brand" href="/" aria-label="Smile Nest Dental home"><span class="brand-mark">{TOOTH_SVG}</span>Smile Nest</a>'
SITE_FOOTER = (
    '<footer class="site-footer"><div class="wrap footer-inner">'
    f'{BRAND_HTML}'
    '<span>Friendly care, clear answers. &copy; 2026 Smile Nest Dental (demo).</span>'
    '<nav class="footer-links" aria-label="Footer"><a href="/">Clinic</a><a href="/visit">Your visit</a><a href="/insights">Insights</a><a href="/dashboard">Dashboard</a></nav>'
    '</div></footer>'
)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Friendly dental care, clear pricing and quick answers from Smile Nest Dental in Pune.">
""" + FAVICON + """
<title>Smile Nest Dental | Care that feels easy</title>
<style>
:root{color-scheme:light;--ink:#173b34;--muted:#556860;--green:#246b59;--green-dark:#174b3e;--mint:#e4f1e9;--cream:#f7f6ef;--paper:#fff;--line:#e4e9e3;--coral:#df795e;--shadow:0 20px 55px #183d3012}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:#fbfcf9;color:var(--ink);font:16px/1.6 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:inherit;text-decoration:none}
button,input,select,textarea{font:inherit}
button,a,select{-webkit-tap-highlight-color:transparent}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #e59a74;outline-offset:3px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.wrap{width:min(1160px,calc(100% - 48px));margin-inline:auto}
.site-header{min-height:82px;display:flex;align-items:center;border-bottom:1px solid #e8ece6;background:#fbfcf9}
.header-inner{display:flex;align-items:center;justify-content:space-between;gap:24px;padding-block:14px}
.brand{display:inline-flex;align-items:center;gap:11px;font-size:19px;font-weight:700;letter-spacing:-.04em;flex-shrink:0}
.brand-mark{display:grid;place-items:center;width:39px;height:39px;border-radius:14px;background:var(--green);color:white}
.brand-mark svg{width:23px;height:23px}
.site-nav{display:flex;align-items:center;flex-wrap:wrap;gap:26px;color:#485d56;font-size:14px;font-weight:600}
.site-nav a{transition:color .16s}
.site-nav a:hover,.text-link:hover{color:var(--green)}
.site-nav a[aria-current="page"]{color:var(--green);font-weight:700;text-decoration:underline;text-underline-offset:6px;text-decoration-thickness:2px}
.nav-cta,.button-primary{display:inline-flex;align-items:center;justify-content:center;gap:9px;border:0;border-radius:999px;background:var(--green);color:#fff;font-weight:700;transition:background .16s,transform .16s}
.nav-cta{padding:11px 18px;font-size:14px;color:#fff}
.site-nav .nav-cta:hover,.button-primary:hover,.complaint-form button:hover{background:var(--green-dark);color:#fff;transform:translateY(-1px)}
.hero{padding:65px 0 74px;background:radial-gradient(ellipse at 10% 12%,#e6f0e8 0,transparent 34%),#f7f8f3}
.hero-grid{display:grid;grid-template-columns:1fr .9fr;gap:68px;align-items:center}
.eyebrow{display:flex;align-items:center;gap:9px;color:var(--green);font-size:12px;font-weight:700;letter-spacing:.13em;text-transform:uppercase}
.eyebrow-dot{width:8px;height:8px;border-radius:50%;background:#76a98b}
h1,h2,h3,p{margin-top:0}
h1{max-width:580px;margin:18px 0 18px;font-size:clamp(42px,5.5vw,68px);line-height:1.04;letter-spacing:-.055em;font-weight:700}
.hero-copy{max-width:470px;color:#556860;font-size:18px;line-height:1.7}
.hero-actions{display:flex;align-items:center;flex-wrap:wrap;gap:20px;margin-top:27px}
.button-primary{min-height:50px;padding:0 22px}
.text-link{color:var(--green);font-weight:700}
.hero-notes{display:flex;flex-wrap:wrap;gap:20px;margin-top:36px;color:#485d56;font-size:13px;font-weight:600}
.hero-notes span{display:flex;align-items:center;gap:8px}
.check{display:grid;place-items:center;width:19px;height:19px;border-radius:50%;background:#deede2;color:var(--green);font-size:12px}
.assistant-card{overflow:hidden;border:1px solid #e8ebe4;border-radius:24px;background:var(--paper);box-shadow:var(--shadow)}
.assistant-head{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:21px 23px;border-bottom:1px solid #edf0eb}
.assistant-title{display:flex;align-items:center;gap:12px}
.assistant-avatar{display:grid;place-items:center;width:42px;height:42px;border-radius:15px;background:#e8f2e9;color:var(--green)}
.assistant-avatar svg{width:23px;height:23px}
.assistant-title strong{display:block;font-size:15px;line-height:1.25}
.assistant-title small{display:block;margin-top:4px;color:var(--muted);font-size:12px}
.assistant-meta{display:flex;align-items:center;gap:10px}
.online{display:flex;align-items:center;gap:6px;color:#3d6b55;font-size:12px;font-weight:700}
.online:before{width:7px;height:7px;border-radius:50%;background:#5fa370;content:""}
.chat-clear{padding:4px 9px;border:1px solid #dce5dc;border-radius:999px;background:#fff;color:var(--muted);font-size:11px;font-weight:600;cursor:pointer}
.chat-clear:hover{border-color:#9bbca5;color:var(--ink);background:#f3f8f2}
.chat-clear[hidden]{display:none}
.assistant-body{padding:20px 22px 0}
.chat-log{display:flex;flex-direction:column;gap:12px;max-height:250px;min-height:136px;overflow:auto;padding:2px 2px 12px;scrollbar-color:#dbe5dc transparent;scrollbar-width:thin}
.chat-line{display:flex;flex-direction:column;align-items:flex-start;gap:4px;max-width:91%}
.chat-line.user{align-self:flex-end;align-items:flex-end}
.chat-label{color:var(--muted);font-size:11px;font-weight:700}
.chat-bubble{white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;padding:11px 14px;border-radius:5px 16px 16px 16px;background:#f0f4ee;color:#27443a;font-size:14px;line-height:1.55}
.chat-line.user .chat-bubble{border-radius:16px 5px 16px 16px;background:var(--green);color:white}
.quick-label{margin:2px 0 8px;color:var(--muted);font-size:12px;font-weight:600}
.quick-prompts{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:16px}
.quick-prompts button{padding:7px 11px;border:1px solid #dce5dc;border-radius:999px;background:white;color:#3d5e50;font-size:12px;font-weight:600;cursor:pointer}
.quick-prompts button:hover:not(:disabled){border-color:#9bbca5;background:#f3f8f2}
.quick-prompts button:disabled{opacity:.55;cursor:wait}
.chat-compose{display:flex;align-items:center;gap:9px;padding:13px 15px;border-top:1px solid #edf0eb}
.chat-compose input{width:100%;min-width:0;height:44px;padding:0 13px;border:1px solid #d9e2d8;border-radius:12px;background:#fbfcfa;color:var(--ink)}
.chat-compose input::placeholder{color:#667870}
.send-button{display:grid;flex:0 0 44px;place-items:center;width:44px;height:44px;border:0;border-radius:13px;background:var(--green);color:white;cursor:pointer;transition:background .16s}
.send-button:hover{background:var(--green-dark)}
.send-button:disabled{opacity:.55;cursor:wait}
.send-button svg{width:19px;height:19px}
.chat-foot{padding:0 16px 14px;color:var(--muted);font-size:11px;text-align:center}
.provider-row{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0 22px 18px;padding-top:14px;border-top:1px solid #f0f2ee;color:var(--muted);font-size:12px;font-weight:500}
.provider-row label{cursor:pointer}
.provider-row select{max-width:140px;padding:5px 8px;border:1px solid #d9e2d8;border-radius:8px;background:#fff;color:var(--ink);font-size:12px}
.section{padding:76px 0}
.section-heading{display:flex;align-items:end;justify-content:space-between;gap:24px;margin-bottom:28px}
.section-heading h2{margin:8px 0 0;font-size:clamp(28px,3vw,39px);line-height:1.15;letter-spacing:-.045em}
.section-heading p{max-width:390px;margin:0;color:var(--muted);font-size:14px}
.service-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.service-card{min-height:188px;padding:22px;border:1px solid var(--line);border-radius:18px;background:#fff;transition:transform .18s,box-shadow .18s}
.service-card:hover{transform:translateY(-3px);box-shadow:0 14px 28px #183d300c}
.service-icon{display:grid;place-items:center;width:40px;height:40px;margin-bottom:21px;border-radius:13px;background:#eaf3eb;color:var(--green)}
.service-icon svg{width:21px;height:21px}
.service-card h3{margin:0 0 5px;font-size:15px}
.service-card p{margin:0;color:var(--muted);font-size:13px}
.service-price{display:block;margin-top:13px;font-size:17px;font-weight:700;letter-spacing:-.03em}
.clinic-band{padding:0 0 76px}
.clinic-panel{display:grid;grid-template-columns:1fr 1fr;overflow:hidden;border-radius:24px;background:var(--green-dark);color:#fff}
.clinic-info{padding:34px 38px}
.clinic-info .eyebrow{color:#b4d7bd}
.clinic-info h2{margin:12px 0 8px;font-size:28px;letter-spacing:-.04em}
.clinic-info p{max-width:430px;margin:0;color:#d2e2da;font-size:14px}
.hours-card{display:flex;flex-direction:column;justify-content:center;gap:10px;padding:30px 38px;background:#235c4c}
.hours-row{display:flex;justify-content:space-between;gap:16px;color:#e4efe7;font-size:13px}
.hours-row strong{color:#fff;font-weight:600}
.demo-note{margin-top:11px;color:#c7ddd2;font-size:12px}
.complaint-section{padding:10px 0 78px}
.complaint-card{display:grid;grid-template-columns:.75fr 1.25fr;gap:30px;align-items:start;padding:32px;border:1px solid var(--line);border-radius:22px;background:#fff}
.complaint-copy h2{margin:8px 0 10px;font-size:27px;line-height:1.2;letter-spacing:-.04em}
.complaint-copy p{color:var(--muted);font-size:14px}
.demo-warning{padding:11px 13px;border-radius:12px;background:#fff4ed;color:#7f4b36;font-size:12px}
.complaint-form{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.field{display:flex;flex-direction:column;gap:5px}
.field.full{grid-column:1/-1}
.field label{color:#3c544b;font-size:12px;font-weight:600}
.complaint-form input,.complaint-form textarea{width:100%;padding:11px 13px;border:1px solid #d9e2d8;border-radius:11px;background:#fbfcfa;color:var(--ink)}
.complaint-form textarea{min-height:92px;resize:vertical}
.complaint-form input::placeholder,.complaint-form textarea::placeholder{color:#667870}
.form-actions{grid-column:1/-1;display:flex;align-items:center;flex-wrap:wrap;gap:14px}
.complaint-form button{min-height:44px;padding:0 18px;border:0;border-radius:999px;background:var(--green);color:#fff;font-weight:700;cursor:pointer;transition:background .16s,transform .16s}
.complaint-form button:disabled{opacity:.6;cursor:wait}
.form-status{margin:0;font-size:13px;font-weight:600;color:var(--green)}
.form-status.error{color:#9d3d28}
.form-status:empty{display:none}
.site-footer{padding:25px 0;border-top:1px solid var(--line);color:var(--muted);font-size:13px}
.footer-inner{display:flex;justify-content:space-between;gap:20px;align-items:center;flex-wrap:wrap}
.footer-links{display:flex;gap:18px;font-weight:600}
.footer-inner a:hover{color:var(--green)}
.insights-main{padding:52px 0 80px}
.insights-intro{margin-bottom:28px}
.insights-intro h1{font-size:clamp(34px,4vw,48px)}
.insights-card{margin:15px 0;padding:22px;border:1px solid var(--line);border-radius:18px;background:#fff;overflow-x:auto}
.insights-card h2{margin-bottom:14px;font-size:20px;letter-spacing:-.03em}
.insights-card table{width:100%;border-collapse:collapse}
.insights-card th,.insights-card td{padding:11px 12px;border-bottom:1px solid var(--line);text-align:left;font-size:14px}
.insights-card th{color:var(--muted);font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;border-bottom-color:#d8e1d8}
.insights-card tr:last-child td{border-bottom:0}
.insights-card .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.insights-bar-cell{width:34%;min-width:120px}
.insights-bar-track{height:8px;border-radius:999px;background:#edf2ec;overflow:hidden}
.insights-bar-fill{height:100%;border-radius:999px;background:var(--green)}
.insights-note{margin-top:22px;color:var(--muted);font-size:13px}
.insights-note a,.inline-link{color:var(--green);font-weight:600;text-decoration:underline;text-underline-offset:3px}
.insights-note a:hover,.inline-link:hover{color:var(--green-dark)}
.inbox-table{width:100%;border-collapse:collapse}
.inbox-table th,.inbox-table td{padding:12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top;font-size:14px}
.inbox-table th{color:var(--muted);font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em}
.inbox-table tr:last-child td{border-bottom:0}
.inbox-meta{color:var(--muted);font-size:13px;white-space:nowrap}
.status-card{max-width:560px;margin:48px auto;padding:34px;border:1px solid var(--line);border-radius:22px;background:#fff}
.status-card h1{margin:12px 0 10px;font-size:32px;letter-spacing:-.04em}
.status-card p{color:var(--muted);margin-bottom:22px}
@media(max-width:850px){.hero-grid{grid-template-columns:1fr;gap:38px}.hero-copy{max-width:600px}.assistant-card{max-width:600px}.service-grid{grid-template-columns:repeat(2,1fr)}.clinic-panel{grid-template-columns:1fr 1fr}.complaint-card{grid-template-columns:1fr}.site-nav{gap:16px}}
@media(max-width:600px){.wrap{width:min(100% - 32px,520px)}.header-inner{flex-wrap:wrap;gap:12px;padding-block:12px}.brand{font-size:17px}.brand-mark{width:35px;height:35px;border-radius:12px}.site-nav{width:100%;justify-content:space-between;gap:10px;font-size:13px;padding-top:10px;border-top:1px solid #edf0eb}.nav-cta{padding:8px 13px;font-size:12px}.hero{padding:44px 0 52px}.hero-grid{gap:30px}h1{font-size:44px}.hero-copy{font-size:16px}.hero-actions{gap:15px}.hero-notes{gap:12px;margin-top:25px;font-size:12px}.assistant-head{padding:17px}.assistant-body{padding:16px 16px 0}.provider-row{margin-inline:16px}.section{padding:54px 0}.section-heading{display:block}.section-heading p{margin-top:12px}.service-grid{gap:9px}.service-card{min-height:170px;padding:16px}.service-icon{margin-bottom:15px}.clinic-band{padding-bottom:54px}.clinic-panel{grid-template-columns:1fr}.clinic-info,.hours-card{padding:25px}.complaint-section{padding-bottom:55px}.complaint-card{gap:18px;padding:21px}.complaint-form{grid-template-columns:1fr}.field.full,.form-actions{grid-column:auto}.insights-bar-cell{display:none}.footer-inner{align-items:flex-start;flex-direction:column}.insights-main{padding:36px 0 60px}}
/* High-contrast colors and larger, easier-to-tap controls. */
:root{--ink:#17324d;--muted:#40556a;--green:#006b61;--green-dark:#004f49;--mint:#e6f5ee;--cream:#fff8df;--paper:#fff;--line:#b8c9c4;--coral:#7a3e00;--shadow:0 18px 42px #17324d18}
body{background:#fffdf6;color:var(--ink);font-size:18px;line-height:1.65}
.skip-link{position:absolute;z-index:10;top:8px;left:8px;padding:12px 18px;transform:translateY(-160%);border-radius:12px;background:#17324d;color:#fff;font-size:18px;font-weight:700}
.skip-link:focus{transform:translateY(0)}
.site-header{min-height:88px;border-bottom:3px solid #e8bc38;background:#fff}
.brand{font-size:22px}
.brand-mark{width:48px;height:48px;border-radius:16px;background:#f6c944;color:#17324d}
.brand-mark svg{width:29px;height:29px}
.site-nav{gap:12px;color:#17324d;font-size:16px}
.site-nav>a:not(.nav-cta){display:inline-flex;min-height:48px;align-items:center;padding:0 10px;border-radius:12px}
.site-nav>a:not(.nav-cta):hover{background:#e6f5ee;color:#004f49}
.nav-cta,.button-primary{min-height:54px;padding:0 22px;background:#006b61;font-size:17px}
.site-nav .nav-cta:hover,.button-primary:hover,.complaint-form button:hover{background:#004f49;transform:none}
.hero{padding:70px 0 78px;background:radial-gradient(circle at 88% 8%,#ffe48a 0 80px,transparent 82px),linear-gradient(135deg,#fff5c9 0%,#fffdf6 68%)}
.hero-grid{gap:52px}
.eyebrow{color:#004f49;font-size:15px;letter-spacing:.07em}
.eyebrow-dot{width:11px;height:11px;background:#d99b00}
h1{max-width:620px;margin:18px 0;font-size:clamp(44px,5vw,66px);line-height:1.1;letter-spacing:-.04em}
.hero-copy{max-width:510px;color:#344a60;font-size:21px;line-height:1.6}
.hero-actions{gap:14px}
.button-primary{min-height:58px;padding-inline:24px;border-radius:16px}
.text-link{display:inline-flex;min-height:48px;align-items:center;padding:0 12px;color:#00584f;font-size:17px;text-decoration:underline;text-underline-offset:4px}
.hero-notes{gap:14px;margin-top:28px;color:#263f57;font-size:16px}
.check{width:26px;height:26px;background:#d5eee3;color:#004f49;font-size:16px}
.assistant-card{border:3px solid #006b61;border-radius:26px;box-shadow:0 16px 36px #17324d20}
.assistant-head{min-height:86px;padding:18px 22px;border-bottom:2px solid #d5e5df;background:#e6f5ee}
.assistant-avatar{width:52px;height:52px;border-radius:17px;background:#f6c944;color:#17324d}
.assistant-avatar svg{width:30px;height:30px}
.assistant-title strong{font-size:20px}
.assistant-title small{color:#344a60;font-size:15px}
.online{color:#004f49;font-size:15px}
.online:before{width:10px;height:10px}
.chat-clear{min-height:48px;padding:8px 14px;border:2px solid #52687a;border-radius:12px;color:#17324d;font-size:15px}
.chat-clear:hover{border-color:#004f49;background:#e6f5ee;color:#17324d}
.assistant-body{padding:20px 22px 0}
.chat-log{min-height:150px;max-height:300px;gap:14px}
.chat-label{color:#344a60;font-size:14px}
.chat-bubble{padding:14px 17px;border-radius:8px 18px 18px 18px;background:#e6f5ee;color:#17324d;font-size:17px;line-height:1.6}
.chat-line.user .chat-bubble{border-radius:18px 8px 18px 18px;background:#00584f;color:#fff}
.quick-label{margin:8px 0 10px;color:#17324d;font-size:16px;font-weight:700}
.quick-prompts{gap:9px;margin-bottom:18px}
.quick-prompts button{min-height:52px;padding:10px 15px;border:2px solid #006b61;border-radius:14px;background:#fff;color:#004f49;font-size:16px;font-weight:700}
.quick-prompts button:hover:not(:disabled){border-color:#004f49;background:#e6f5ee}
.chat-compose{gap:10px;padding:14px 16px;border-top:2px solid #d5e5df}
.chat-compose input{min-height:56px;padding:0 15px;border:2px solid #718398;border-radius:14px;background:#fff;color:#17324d;font-size:17px}
.chat-compose input::placeholder,.complaint-form input::placeholder,.complaint-form textarea::placeholder{color:#40556a}
.send-button{display:flex;flex:0 0 auto;min-width:100px;min-height:56px;align-items:center;justify-content:center;gap:8px;padding:0 14px;border-radius:14px;background:#006b61;font-size:17px;font-weight:700}
.send-button:hover{background:#004f49}
.send-button svg{width:21px;height:21px}
.chat-foot{padding:4px 16px 14px;color:#344a60;font-size:14px}
.provider-row{margin:0 22px 18px;padding-top:14px;border-top:2px solid #d5e5df;color:#263f57;font-size:15px}
.provider-row select{min-height:48px;max-width:180px;padding:8px 12px;border:2px solid #718398;border-radius:12px;color:#17324d;font-size:15px}
.section{padding:72px 0}
.section-heading h2{color:#17324d;font-size:clamp(30px,3vw,42px)}
.section-heading p{color:#344a60;font-size:17px;line-height:1.65}
.service-grid{gap:16px}
.service-card{min-height:205px;padding:22px;border:2px solid #b8c9c4;border-radius:20px;background:#fff;box-shadow:0 5px 0 #e8bc38}
.service-card:hover{transform:none;box-shadow:0 5px 0 #e8bc38}
.service-icon{width:48px;height:48px;background:#e6f5ee;color:#004f49}
.service-icon svg{width:25px;height:25px}
.service-card h3{font-size:19px}
.service-card p{color:#344a60;font-size:16px}
.service-price{margin-top:12px;color:#004f49;font-size:21px}
.clinic-panel{border:3px solid #17324d;border-radius:26px;background:#17324d}
.clinic-info{padding:38px}
.clinic-info .eyebrow{color:#ffdf73}
.clinic-info h2{font-size:32px}
.clinic-info p{color:#f1f5fa;font-size:17px}
.hours-card{gap:14px;padding:34px;background:#00584f}
.hours-row{color:#f4fffb;font-size:16px}
.hours-row strong{color:#fff;font-size:17px}
.demo-note{color:#e6f5ee;font-size:15px}
.complaint-card{gap:36px;padding:36px;border:2px solid #b8c9c4;border-radius:24px;background:#fff}
.complaint-copy h2{font-size:30px}
.complaint-copy p{color:#344a60;font-size:17px}
.demo-warning{padding:14px 16px;border:2px solid #d99b00;border-radius:14px;background:#fff4c4;color:#493400;font-size:15px;line-height:1.55}
.complaint-form{gap:16px}
.field{gap:7px}
.field label{color:#17324d;font-size:16px;font-weight:700}
.complaint-form input,.complaint-form textarea{min-height:52px;padding:12px 14px;border:2px solid #718398;border-radius:13px;background:#fff;color:#17324d;font-size:17px}
.complaint-form textarea{min-height:120px}
.complaint-form button{min-height:54px;padding-inline:22px;border-radius:14px;background:#006b61;font-size:17px}
.form-status{font-size:16px}
.site-footer{padding:28px 0;border-top:2px solid #d4dfdc;color:#344a60;font-size:15px}
.footer-links{gap:10px}
.footer-links a{display:inline-flex;min-height:48px;align-items:center;padding-inline:10px;text-decoration:underline;text-underline-offset:3px}
.insights-card{border:2px solid #b8c9c4;border-radius:20px}
.insights-card th{color:#344a60}
.insights-note{color:#344a60;font-size:15px;line-height:1.6}
.insights-note a,.inline-link{color:#00584f}
.status-card{border:2px solid #b8c9c4;border-radius:24px}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:4px solid #9a3e00;outline-offset:3px}
@media(max-width:850px){.hero{padding:52px 0 58px}.hero-grid{gap:30px}.hero-copy{font-size:19px}.assistant-card{max-width:680px}.clinic-panel{grid-template-columns:1fr}.service-grid{grid-template-columns:repeat(2,1fr)}}
@media(max-width:600px){.wrap{width:min(100% - 32px,520px)}.site-header{min-height:0}.header-inner{gap:12px;padding-block:14px}.brand{font-size:20px}.brand-mark{width:44px;height:44px}.site-nav{justify-content:flex-start;gap:6px;padding-top:10px;border-top:2px solid #e8bc38;font-size:15px}.site-nav>a:not(.nav-cta){padding-inline:7px}.nav-cta{min-height:48px;padding:8px 12px;font-size:15px}.hero{padding:42px 0 48px;background:linear-gradient(145deg,#fff5c9,#fffdf6 75%)}.hero-grid{gap:28px}h1{font-size:44px}.hero-copy{font-size:18px}.hero-actions{gap:8px}.hero-notes{gap:10px;font-size:14px}.assistant-head{padding:14px}.assistant-body{padding:16px 14px 0}.chat-log{min-height:130px}.quick-prompts button{flex:1 1 100%;text-align:left}.chat-compose{gap:8px;padding:12px}.chat-compose input{min-width:0;font-size:16px}.send-button{min-width:84px;padding-inline:10px}.provider-row{margin-inline:14px}.section{padding:52px 0}.section-heading{display:block}.section-heading p{margin-top:12px}.service-grid{gap:12px}.service-card{min-height:190px;padding:16px}.service-icon{margin-bottom:14px}.clinic-band{padding-bottom:52px}.clinic-info,.hours-card{padding:24px}.hours-row{align-items:flex-start;flex-direction:column;gap:2px}.complaint-section{padding-bottom:52px}.complaint-card{gap:18px;padding:22px}.complaint-form{grid-template-columns:1fr}.field.full,.form-actions{grid-column:auto}.footer-inner{align-items:flex-start;flex-direction:column}}
.hero-kicker-row{display:flex;align-items:center;justify-content:space-between;gap:14px;max-width:560px;margin-bottom:14px}
.hero-kicker-row .eyebrow{margin:0}
.smile-mascot{display:grid;flex:0 0 112px;place-items:center;width:112px;height:112px;animation:tooth-bob 2.2s ease-in-out 3 both}
.smile-mascot svg{width:100%;height:100%;overflow:visible}
 .smile-mascot svg{filter:drop-shadow(0 8px 7px #17324d20)}
.smile-mouth{transform-box:fill-box;transform-origin:center;animation:smile-grow 2.2s ease-in-out 3 both}
@keyframes tooth-bob{0%,100%{transform:translateY(0) rotate(0)}35%{transform:translateY(-9px) rotate(-5deg)}70%{transform:translateY(1px) rotate(4deg)}}
@keyframes smile-grow{0%,100%{transform:scaleX(1)}45%,70%{transform:scaleX(1.3)}}
@media(prefers-reduced-motion:reduce){.smile-mascot,.smile-mouth{animation:none!important}}
@media(max-width:600px){.hero-kicker-row{max-width:none}.smile-mascot{flex-basis:92px;width:92px;height:92px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{transition:none!important}}
</style>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<header class="site-header"><div class="wrap header-inner">
""" + BRAND_HTML + """
<nav class="site-nav" aria-label="Main navigation"><a href="#care">Prices &amp; care</a><a href="/visit">Your visit</a><a href="/insights">Insights</a><a href="/dashboard">Dashboard</a><a class="nav-cta" href="#assistant">Ask us <span aria-hidden="true">↗</span></a></nav>
</div></header>
<main id="main-content">
<section class="hero"><div class="wrap hero-grid">
<div><div class="hero-kicker-row"><div class="eyebrow"><span class="eyebrow-dot"></span> Friendly dental care</div><div class="smile-mascot" aria-hidden="true"><svg viewBox="0 0 100 100" focusable="false"><circle cx="50" cy="50" r="47" fill="#f6c944"/><path d="M29 35c0-8 7-12 14-7 4 3 10 3 14 0 7-5 14-1 14 7 0 13-7 35-13 37-5 2-5-13-8-13s-3 15-8 13c-6-2-13-24-13-37Z" fill="#fff" stroke="#17324d" stroke-width="3"/><circle cx="41" cy="43" r="3" fill="#17324d"/><circle cx="59" cy="43" r="3" fill="#17324d"/><circle cx="35" cy="51" r="3" fill="#ed967f"/><circle cx="65" cy="51" r="3" fill="#ed967f"/><path class="smile-mouth" d="M41 51q9 11 18 0" fill="none" stroke="#006b61" stroke-width="3.5" stroke-linecap="round"/></svg></div></div>
<h1>A happy, easy dental visit.</h1>
<p class="hero-copy">Friendly answers. Clear prices. A kind team ready to help.</p>
<div class="hero-actions"><a class="button-primary" href="#assistant">Ask us a question <span aria-hidden="true">↗</span></a><a class="text-link" href="#care">See prices</a><a class="text-link" href="/visit">See what a check-up is like</a></div>
<div class="hero-notes"><span><span class="check" aria-hidden="true">✓</span> Know prices first</span><span><span class="check" aria-hidden="true">✓</span> Walk-ins welcome</span></div>
</div>
<section class="assistant-card" id="assistant" aria-label="Ask the clinic assistant">
<div class="assistant-head"><div class="assistant-title"><span class="assistant-avatar">""" + TOOTH_SVG + """</span><span><strong>Ask Smile Nest</strong><small>We’re happy to help</small></span></div><div class="assistant-meta"><button type="button" class="chat-clear" id="chat-clear" hidden>Start over</button><span class="online">Ready</span></div></div>
<div class="assistant-body"><div class="chat-log" id="chat-log" role="log" aria-live="polite" aria-relevant="additions text"><div class="chat-line"><span class="chat-label">Smile Nest</span><div class="chat-bubble">Hi! Ask about prices, opening times, or visits. You can tap a question below.</div></div></div>
<p class="quick-label">Tap a question to start</p><div class="quick-prompts"><button type="button" data-question="How much is a cleaning?">What does cleaning cost?</button><button type="button" data-question="Are you open on Sunday?">When are you open?</button><button type="button" data-question="Can I book an appointment?">How do I book?</button></div></div>
<form class="chat-compose" id="chat-form"><label for="chat-question" class="sr-only">Type your question</label><input id="chat-question" required maxlength="300" autocomplete="off" placeholder="Type your question here"><button class="send-button" type="submit" aria-label="Send your question"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m5 12 14-7-4.5 14-2.8-5.7L5 12Z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="m11.7 13.3 4.1-4.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg><span>Send</span></button></form>
<div class="chat-foot" id="provider-status">Built-in clinic FAQs are ready. Please don’t share personal health details.</div>
<div class="provider-row"><label for="ai">Answer source</label><select id="ai"><option value="auto">Automatic</option></select></div>
</section>
</div></section>
<section class="section" id="care"><div class="wrap">
<div class="section-heading"><div><div class="eyebrow"><span class="eyebrow-dot"></span> Care, without the guesswork</div><h2>Know what to expect.</h2></div><p>Simple starting prices for common visits. Your dentist can explain the right care and final cost after an assessment.</p></div>
<div class="service-grid">
<article class="service-card"><span class="service-icon"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.3" stroke="currentColor" stroke-width="1.7"/><path d="m15.5 15.5 4 4M8.3 10.8h5M10.8 8.3v5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg></span><h3>Consultation</h3><p>Start with a conversation</p><strong class="service-price">₹300</strong></article>
<article class="service-card"><span class="service-icon"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 4.5v15M4.5 12h15" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></span><h3>Cleaning</h3><p>Scaling &amp; polishing</p><strong class="service-price">₹1,200</strong></article>
<article class="service-card"><span class="service-icon"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M4.5 8.5h15v10h-15zM8 8.5V6h8v2.5M8 12h8" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/></svg></span><h3>Filling</h3><p>For a cavity</p><strong class="service-price">From ₹1,000</strong></article>
<article class="service-card"><span class="service-icon"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3.8v3.5m0 9.4v3.5M3.8 12h3.5m9.4 0h3.5M6.2 6.2l2.5 2.5m6.6 6.6 2.5 2.5m0-11.6-2.5 2.5m-6.6 6.6-2.5 2.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/><circle cx="12" cy="12" r="3.3" stroke="currentColor" stroke-width="1.7"/></svg></span><h3>Root canal</h3><p>Depends on the tooth</p><strong class="service-price">From ₹4,500</strong></article>
</div></div></section>
<section class="clinic-band"><div class="wrap clinic-panel"><div class="clinic-info"><div class="eyebrow"><span class="eyebrow-dot"></span> Smile Nest Dental</div><h2>A little easier to plan.</h2><p>Visit us in Pune. Walk-ins are welcome, or ask our assistant about arranging a time that works for you. Payments: UPI, card, or cash.</p></div><div class="hours-card"><div class="hours-row"><strong>Monday – Saturday</strong><span>10:00 AM – 8:00 PM</span></div><div class="hours-row"><strong>Sunday</strong><span>10:00 AM – 1:00 PM</span></div><div class="demo-note">Demo clinic details. Phone: +91 00000 00000 (dummy number).</div></div></div></section>
<section class="complaint-section" id="complaint"><div class="wrap complaint-card"><div class="complaint-copy"><div class="eyebrow"><span class="eyebrow-dot"></span> We’re listening</div><h2>Need to share feedback?</h2><p>Send a note to the clinic team and they’ll follow up.</p><div class="demo-warning">This is a practice demo. Use made-up details only—never submit real personal or health information.</div></div>
<form class="complaint-form" id="complaint-form" method="post" action="/complaint"><div class="field"><label for="complaint-name">Your name</label><input id="complaint-name" name="name" required maxlength="80" autocomplete="name" placeholder="e.g. Asha Kulkarni"></div><div class="field"><label for="complaint-phone">Phone number</label><input id="complaint-phone" name="phone" type="tel" inputmode="tel" required maxlength="20" autocomplete="tel" placeholder="+91 00000 00000"></div><div class="field full"><label for="complaint-message">Your message</label><textarea id="complaint-message" name="message" required maxlength="500" placeholder="What would you like us to know?"></textarea></div><div class="form-actions"><button type="submit">Send feedback <span aria-hidden="true">↗</span></button><p class="form-status" id="complaint-status" role="status" aria-live="polite"></p></div></form>
</div></section>
</main>
""" + SITE_FOOTER + """
<script>
const hist=[];
const form=document.getElementById('chat-form');
const questionInput=document.getElementById('chat-question');
const aiSelect=document.getElementById('ai');
const chatLog=document.getElementById('chat-log');
const providerStatus=document.getElementById('provider-status');
const sendButton=form.querySelector('button[type="submit"]');
const clearButton=document.getElementById('chat-clear');
const quickButtons=document.querySelectorAll('[data-question]');
const complaintForm=document.getElementById('complaint-form');
const complaintStatus=document.getElementById('complaint-status');

fetch('/providers')
  .then(response=>{if(!response.ok)throw new Error('Provider request failed');return response.json()})
  .then(providers=>{
    providers.forEach(name=>aiSelect.add(new Option(name,name)));
    providerStatus.textContent=providers.length
      ? 'AI is available. Please don’t share personal health details.'
      : 'Built-in clinic FAQs are ready. Please don’t share personal health details.';
  })
  .catch(()=>{providerStatus.textContent='Built-in clinic FAQs are ready. AI provider status is unavailable.'});

function setChatBusy(busy){
  sendButton.disabled=busy;
  quickButtons.forEach(button=>{button.disabled=busy});
}

function addMessage(text,role){
  const line=document.createElement('div');
  line.className='chat-line'+(role==='user'?' user':'');
  const label=document.createElement('span');
  label.className='chat-label';
  label.textContent=role==='user'?'You':'Smile Nest';
  const bubble=document.createElement('div');
  bubble.className='chat-bubble';
  bubble.textContent=text;
  line.append(label,bubble);
  chatLog.append(line);
  chatLog.scrollTop=chatLog.scrollHeight;
  return bubble;
}

form.addEventListener('submit',async event=>{
  event.preventDefault();
  const text=questionInput.value.trim();
  if(!text)return;
  setChatBusy(true);
  questionInput.value='';
  clearButton.hidden=false;
  addMessage(text,'user');
  const output=addMessage('Thinking…','assistant');
  try{
    const response=await fetch('/chat',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({message:text,ai:aiSelect.value,history:hist.slice(-8)})
    });
    const data=await response.json();
    output.textContent=data.reply+(data.by?'\\n— '+data.by:'');
    if(response.ok)hist.push({role:'user',content:text},{role:'assistant',content:data.reply});
  }catch{
    output.textContent='Could not reach the assistant. Check your connection and try again.';
  }finally{
    setChatBusy(false);
    questionInput.focus();
  }
});

clearButton.addEventListener('click',()=>{
  hist.length=0;
  chatLog.replaceChildren();
  addMessage('Hi! Ask about prices, opening times, or visits. You can tap a question below.','assistant');
  clearButton.hidden=true;
  questionInput.focus();
});

quickButtons.forEach(button=>{
  button.addEventListener('click',()=>{
    questionInput.value=button.dataset.question;
    form.requestSubmit();
  });
});

complaintForm.addEventListener('submit',async event=>{
  event.preventDefault();
  const submitBtn=complaintForm.querySelector('button[type="submit"]');
  submitBtn.disabled=true;
  complaintStatus.className='form-status';
  complaintStatus.textContent='Sending…';
  try{
    const response=await fetch('/complaint',{
      method:'POST',
      headers:{'Accept':'application/json'},
      body:new FormData(complaintForm)
    });
    const data=await response.json().catch(()=>({}));
    if(response.ok){
      complaintForm.reset();
      complaintStatus.textContent=data.message||'Saved for the clinic team.';
    }else{
      complaintStatus.className='form-status error';
      complaintStatus.textContent=data.message||'Please fill in every field.';
    }
  }catch{
    complaintStatus.className='form-status error';
    complaintStatus.textContent='Could not send feedback. Please try again.';
  }finally{
    submitBtn.disabled=false;
  }
});
</script>
</body></html>"""

@app.get("/")
def home():
    return PAGE

def _clinic_styles():
    return PAGE[PAGE.index("<style>"):PAGE.index("</style>") + 8]

INSIGHTS = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + FAVICON + """<title>No-show insights | Smile Nest Dental</title>""" + _clinic_styles() + """</head><body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<header class="site-header"><div class="wrap header-inner">""" + BRAND_HTML + """<nav class="site-nav" aria-label="Main navigation"><a href="/">Clinic</a><a href="/visit">Your visit</a><a href="/insights" aria-current="page">Insights</a><a href="/dashboard">Dashboard</a><a class="nav-cta" href="/#assistant">Ask a question <span aria-hidden="true">↗</span></a></nav></div></header>
<main class="wrap insights-main" id="main-content"><div class="insights-intro"><div class="eyebrow"><span class="eyebrow-dot"></span> Data stories</div><h1>Why are appointments missed?</h1></div>
{% if not d %}<section class="insights-card"><p>No data yet. Run build_stats.py (see README).</p></section>{% else %}
<section class="insights-card"><p style="margin:0;font-size:18px"><strong>{{ "{:,}".format(d.total) }}</strong> appointments · <strong>{{ (100*d.missed/d.total)|round(1) }}%</strong> missed overall.</p></section>
{% for name, g in d.groups.items() %}<section class="insights-card"><h2>{{ name }}</h2><table><thead><tr><th>Group</th><th class="insights-bar-cell">Share missed</th><th class="num">Missed</th><th class="num">Visits</th></tr></thead><tbody>{% for k, v in g.items() %}{% set pct = (100*v[1]/v[0])|round(1) %}<tr><td>{{ k ~ (' days' if name == 'Days booked ahead' and k != 'Same day' else '') }}</td><td class="insights-bar-cell"><div class="insights-bar-track" aria-hidden="true"><div class="insights-bar-fill" style="width:{{ [pct * 2.5, 100]|min }}%"></div></div></td><td class="num">{{ pct }}%</td><td class="num">{{ "{:,}".format(v[0]) }}</td></tr>{% endfor %}</tbody></table></section>{% endfor %}
<p class="insights-note">These are patterns, not proof of cause. Data: public health appointments in Brazil, not this clinic. Source: <a href="https://www.kaggle.com/joniarroba/noshowappointments">Medical Appointment No Shows</a> (Joni Hoppen, Kaggle), CC BY-NC-SA 4.0; totals calculated from it.</p>{% endif %}</main>""" + SITE_FOOTER + """</body></html>"""

@app.get("/insights")
def insights():
    path = os.path.join(app.root_path, "stats.json")
    d = None
    if os.path.exists(path):
        with open(path) as f:
            d = json.load(f)
    return render_template_string(INSIGHTS, d=d)

VISIT_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">""" + FAVICON + """<title>Your check-up | Smile Nest Dental</title>""" + _clinic_styles() + """<style>
.visit-hero{padding:52px 0 44px;background:linear-gradient(135deg,#fff4c4 0%,#fffdf6 54%,#e6f5ee 100%)}
.visit-hero-grid{display:grid;grid-template-columns:1fr 1fr;gap:36px;align-items:center}
.visit-hero h1{max-width:560px;margin:14px 0 16px;font-size:clamp(42px,5vw,62px);line-height:1.05}
.visit-intro{max-width:520px;color:#344a60;font-size:19px}
.visit-actions{display:flex;align-items:center;flex-wrap:wrap;gap:18px;margin-top:24px}
.visit-promise{margin:20px 0 0;color:#004f49;font-size:16px;font-weight:700}
.visit-art{position:relative;padding:14px;border:2px solid #e8bc38;border-radius:30px;background:#fff;box-shadow:0 16px 36px #17324d18}
.visit-art svg{display:block;width:100%;height:auto}
.visit-steps{padding:54px 0 30px}
.visit-steps h2,.visit-comfort h2{margin:0;color:#17324d;font-size:clamp(28px,3.2vw,40px);line-height:1.15}
.visit-section-intro{max-width:680px;margin:12px 0 24px;color:#344a60;font-size:17px}
.visit-step-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.visit-step{position:relative;min-height:225px;padding:22px;border:2px solid #b8c9c4;border-radius:22px;background:#fff;box-shadow:0 5px 0 #e8bc38}
.visit-step-top{display:flex;align-items:center;gap:12px;margin-bottom:18px}
.visit-step-number{display:grid;place-items:center;flex:0 0 48px;width:48px;height:48px;border-radius:16px;background:#006b61;color:#fff;font-size:22px;font-weight:800}
.visit-step-icon{display:grid;place-items:center;width:48px;height:48px;border-radius:16px;background:#e6f5ee;color:#004f49}
.visit-step-icon svg{width:28px;height:28px}
.visit-step h3{margin:0 0 8px;color:#004f49;font-size:21px;line-height:1.2}
.visit-step p{margin:0;color:#344a60;font-size:16px;line-height:1.6}
.visit-comfort{display:grid;grid-template-columns:auto 1fr;gap:18px;align-items:start;margin:28px 0 60px;padding:24px;border:2px solid #b8c9c4;border-radius:22px;background:#e6f5ee}
.comfort-icon{display:grid;place-items:center;width:54px;height:54px;border-radius:18px;background:#f6c944;color:#17324d;font-size:27px;font-weight:800}
.visit-comfort h2{font-size:25px}
.visit-comfort p{margin:7px 0 0;color:#263f57;font-size:17px}
.visit-bottom-link{display:inline-flex;min-height:48px;align-items:center;margin-top:14px;color:#004f49;font-size:16px;font-weight:700;text-decoration:underline;text-underline-offset:4px}
.visit-scene-tooth{transform-origin:center;animation:tooth-bob 2.2s ease-in-out 3 both}
@media(max-width:850px){.visit-hero-grid{grid-template-columns:1fr;gap:24px}.visit-art{max-width:600px}.visit-step-grid{grid-template-columns:1fr}.visit-step{min-height:0}}
@media(max-width:600px){.visit-hero{padding:34px 0 30px}.visit-hero h1{font-size:42px}.visit-intro{font-size:18px}.visit-art{padding:8px;border-radius:22px}.visit-steps{padding-top:38px}.visit-step{padding:18px}.visit-comfort{grid-template-columns:1fr;margin-bottom:40px;padding:19px}}
@media(prefers-reduced-motion:reduce){.visit-scene-tooth{animation:none!important}}
</style></head><body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<header class="site-header"><div class="wrap header-inner">""" + BRAND_HTML + """<nav class="site-nav" aria-label="Main navigation"><a href="/">Clinic</a><a href="/visit" aria-current="page">Your visit</a><a href="/insights">Insights</a><a href="/dashboard">Dashboard</a><a class="nav-cta" href="/#assistant">Ask a question <span aria-hidden="true">↗</span></a></nav></div></header>
<main id="main-content">
<section class="visit-hero"><div class="wrap visit-hero-grid"><div><div class="eyebrow"><span class="eyebrow-dot"></span> A friendly first visit</div><h1>Your check-up, step by step.</h1><p class="visit-intro">Not sure what to expect? Here’s a simple guide to a common check-up. You can ask questions and ask the dentist to explain things as you go.</p><div class="visit-actions"><a class="button-primary" href="/#assistant">Ask us anything <span aria-hidden="true">↗</span></a><a class="text-link" href="/#care">See starting prices</a></div><p class="visit-promise">No silly questions. It’s okay to ask the dentist to pause.</p></div>
<div class="visit-art"><svg viewBox="0 0 460 340" role="img" aria-labelledby="visit-scene-title visit-scene-desc"><title id="visit-scene-title">A friendly check-up</title><desc id="visit-scene-desc">A dentist and a young patient talk during a gentle tooth check using a small mirror.</desc><rect x="4" y="4" width="452" height="332" rx="34" fill="#fff8df"/><circle cx="78" cy="74" r="26" fill="#f6c944"/><circle cx="387" cy="273" r="38" fill="#e6f5ee"/><path d="M37 275c55-24 110-23 160 0m93-197c45-16 84-10 122 9" fill="none" stroke="#e8bc38" stroke-width="4" stroke-linecap="round" stroke-dasharray="2 13"/><rect x="79" y="188" width="65" height="89" rx="24" fill="#d6e9df" stroke="#17324d" stroke-width="5"/><rect x="98" y="254" width="127" height="28" rx="14" fill="#006b61"/><path d="M124 275v24m82-24v24" stroke="#17324d" stroke-width="6" stroke-linecap="round"/><path d="M134 199c4-17 19-28 39-28h18c24 0 43 17 43 40v57h-79c-15 0-27-12-27-27v-42Z" fill="#f6c944" stroke="#17324d" stroke-width="5" stroke-linejoin="round"/><circle cx="172" cy="133" r="48" fill="#f2c6a7" stroke="#17324d" stroke-width="5"/><path d="M127 133c-1-37 18-61 49-61 27 0 44 17 45 45-14-2-26-11-34-22-12 16-34 25-60 24Z" fill="#17324d"/><circle cx="157" cy="137" r="3.5" fill="#17324d"/><circle cx="187" cy="137" r="3.5" fill="#17324d"/><path d="M158 155q14 12 28 0" fill="none" stroke="#9b4d43" stroke-width="3.5" stroke-linecap="round"/><path d="M238 197c8-16 23-26 43-26h26c17 0 31 9 39 24l16 48h-54l-14-24-16 24h-50Z" fill="#fff" stroke="#17324d" stroke-width="5" stroke-linejoin="round"/><path d="m295 197-11 20 17 8 15-28" fill="#e6f5ee" stroke="#17324d" stroke-width="4" stroke-linejoin="round"/><circle cx="308" cy="130" r="43" fill="#eebd9c" stroke="#17324d" stroke-width="5"/><path d="M267 124c0-34 17-54 44-54 26 0 42 17 43 44-17-2-29-9-39-22-10 16-26 26-48 32Z" fill="#17324d"/><circle cx="294" cy="132" r="3.5" fill="#17324d"/><circle cx="322" cy="132" r="3.5" fill="#17324d"/><path d="M296 150q12 10 24 0" fill="none" stroke="#9b4d43" stroke-width="3.5" stroke-linecap="round"/><path d="M268 204c-12 15-26 19-39 11l-20-20" fill="none" stroke="#eebd9c" stroke-width="13" stroke-linecap="round"/><path d="m212 196 14-13" stroke="#718398" stroke-width="5" stroke-linecap="round"/><circle cx="224" cy="181" r="10" fill="#fff" stroke="#006b61" stroke-width="4"/><g class="visit-scene-tooth" aria-hidden="true"><circle cx="385" cy="97" r="42" fill="#f6c944"/><path d="M360 88c0-7 6-10 12-6 4 2 8 2 12 0 6-4 12-1 12 6 0 11-6 28-11 30-4 1-4-10-7-10s-3 11-7 10c-5-2-11-19-11-30Z" fill="#fff" stroke="#17324d" stroke-width="2.5"/><circle cx="374" cy="94" r="2.5" fill="#17324d"/><circle cx="390" cy="94" r="2.5" fill="#17324d"/><path d="M374 104q8 8 16 0" fill="none" stroke="#006b61" stroke-width="2.5" stroke-linecap="round"/></g><path d="M228 183 211 198" stroke="#718398" stroke-width="3" stroke-linecap="round"/></svg></div></div></section>
<section class="wrap visit-steps" aria-labelledby="visit-steps-title"><div class="eyebrow"><span class="eyebrow-dot"></span> Three little steps</div><h2 id="visit-steps-title">Here’s what usually happens.</h2><p class="visit-section-intro">A check-up is mostly a conversation and a careful look. The exact visit can be different for each person.</p><ol class="visit-step-grid">
<li class="visit-step"><div class="visit-step-top"><span class="visit-step-number" aria-hidden="true">1</span><span class="visit-step-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M4 5.5h16v11H11l-4.5 3v-3H4z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M8 9h8M8 13h5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></span></div><h3>Say hello and chat</h3><p>Tell the dentist how your teeth feel or if anything is worrying you. You can bring a grown-up or support person.</p></li>
<li class="visit-step"><div class="visit-step-top"><span class="visit-step-number" aria-hidden="true">2</span><span class="visit-step-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M5 8c0-2 1.4-3 3.2-3 1.5 0 2.2.7 3.8.7s2.3-.7 3.8-.7C17.6 5 19 6 19 8c0 3-2.1 10-4 10-1.6 0-1.1-4-3-4s-1.4 4-3 4C7.1 18 5 11 5 8Z" stroke="currentColor" stroke-width="1.7"/><circle cx="18.5" cy="18.5" r="3" fill="#fff" stroke="#006b61" stroke-width="1.5"/><path d="m20.7 20.7 1.5 1.5" stroke="#006b61" stroke-width="1.5" stroke-linecap="round"/></svg></span></div><h3>Have a gentle look</h3><p>The dentist may use a small mirror and light to look at your teeth and gums.</p></li>
<li class="visit-step"><div class="visit-step-top"><span class="visit-step-number" aria-hidden="true">3</span><span class="visit-step-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none"><path d="M6 4.5h12v16H6zM9 9l1.5 1.5L14 7M9 15h6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span></div><h3>Talk about next steps</h3><p>The dentist explains what they noticed and answers your questions. Ask them to explain any suggested care before it starts.</p></li>
</ol>
<aside class="visit-comfort" aria-labelledby="visit-comfort-title"><span class="comfort-icon" aria-hidden="true">?</span><div><h2 id="visit-comfort-title">Feeling nervous is okay.</h2><p>Tell the dentist. You can ask for things to be explained, or ask for a pause at any time.</p><a class="visit-bottom-link" href="/#assistant">Ask Smile Nest a question <span aria-hidden="true"> ↗</span></a></div></aside></section>
</main>""" + SITE_FOOTER + """</body></html>"""

@app.get("/visit")
def visit():
    return VISIT_PAGE

@app.post("/chat")
def chat():
    now = time.time()
    hits[:] = [t for t in hits if now - t < 3600]
    if len(hits) >= 60:
        return jsonify(reply="The demo is busy. Try again later."), 429
    hits.append(now)
    data = request.get_json(silent=True) or {}
    history = [{"role": m["role"], "content": str(m.get("content", ""))[:600]}
               for m in data.get("history", [])[-8:] if m.get("role") in ("user", "assistant")]
    answer, by = assistant.reply(str(data.get("message", ""))[:300], data.get("ai", "auto"), history)
    return jsonify(reply=answer, by=by)

@app.get("/dashboard")
def dashboard():
    with open(os.path.join(app.root_path, "noshow-dashboard.html"), encoding="utf-8") as f:
        page = f.read()
    clinic_ui = FAVICON + """<style>
:root{color-scheme:light;--bg:#fffdf6;--fg:#17324d;--card:#fff}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#fffdf6;--fg:#17324d;--card:#fff;color-scheme:light}}
*{box-sizing:border-box}
body{background:#fffdf6;color:#17324d;font:17px/1.65 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
a:focus-visible,select:focus-visible,summary:focus-visible{outline:4px solid #9a3e00;outline-offset:3px}
.skip-link{position:absolute;z-index:10;top:8px;left:8px;padding:12px 18px;transform:translateY(-160%);border-radius:12px;background:#17324d;color:#fff;font-size:18px;font-weight:700}
.skip-link:focus{transform:translateY(0)}
.clinic-nav{min-height:88px;display:flex;align-items:center;border-bottom:3px solid #e8bc38;background:#fff}
.clinic-nav-inner{display:flex;align-items:center;justify-content:space-between;gap:24px;width:min(1160px,calc(100% - 48px));margin:auto;padding-block:14px}
.brand{display:inline-flex;align-items:center;gap:11px;color:#17324d;font-size:22px;font-weight:700;letter-spacing:-.04em;text-decoration:none;flex-shrink:0}
.brand-mark{display:grid;place-items:center;width:48px;height:48px;border-radius:16px;background:#f6c944;color:#17324d}
.brand-mark svg{width:23px;height:23px}
.clinic-links{display:flex;align-items:center;flex-wrap:wrap;gap:12px}
.clinic-links a{display:inline-flex;min-height:48px;align-items:center;padding:0 10px;border-radius:12px;color:#17324d;font-size:16px;font-weight:600;text-decoration:none;transition:color .16s}
.clinic-links a:hover{background:#e6f5ee;color:#004f49}
.clinic-links a[aria-current="page"]{color:#00584f;font-weight:700;text-decoration:underline;text-underline-offset:6px;text-decoration-thickness:2px}
.clinic-links .nav-cta{display:inline-flex;min-height:54px;align-items:center;gap:9px;padding:0 22px;border-radius:14px;background:#006b61;color:#fff;font-size:17px;font-weight:700;transition:background .16s}
.clinic-links .nav-cta:hover{background:#004f49;color:#fff}
main{max-width:1160px;margin:auto;padding:48px 24px 72px}
h1{color:#17324d;font-size:clamp(36px,4vw,50px);letter-spacing:-.04em}
h2{margin-top:32px;color:#17324d;letter-spacing:-.03em}
main a{color:#00584f;font-weight:600;text-decoration:underline;text-underline-offset:3px}
main a:hover{color:#004f49}
p.big{padding:18px 20px;border:2px solid #b8c9c4;border-radius:18px;background:#fff;color:#00584f;font-size:1.35rem;font-weight:700;font-variant-numeric:tabular-nums}
select{min-height:48px;padding:8px 12px;border:2px solid #718398;border-radius:12px;background:#fff;color:#17324d;font-size:16px}
.s{overflow-x:auto;border:2px solid #b8c9c4;border-radius:18px;background:#fff}
table{border-collapse:collapse;width:100%;background:#fff}
td,th{padding:13px 15px;border:0;border-bottom:1px solid #d4dfdc;text-align:left;font-size:16px;font-variant-numeric:tabular-nums}
th{color:#344a60;font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:.05em}
tr:last-child td{border-bottom:0}
details{margin-top:10px;padding:14px 16px;border:2px solid #b8c9c4;border-radius:14px;background:#fff}
summary{min-height:48px;display:flex;align-items:center;cursor:pointer;font-size:16px;font-weight:700;color:#00584f}
details p{margin:10px 0 0;color:#344a60;font-size:16px}
.site-footer{padding:28px 0;border-top:2px solid #d4dfdc;color:#344a60;font-size:15px}
.wrap{width:min(1160px,calc(100% - 48px));margin-inline:auto}
.footer-inner{display:flex;justify-content:space-between;gap:20px;align-items:center;flex-wrap:wrap}
.footer-links{display:flex;gap:18px;font-weight:600}
.footer-inner a{color:inherit;text-decoration:none}
 .footer-inner a:hover{color:#004f49}
@media(max-width:600px){.clinic-nav-inner,.wrap{width:min(100% - 32px,520px)}.clinic-nav-inner{flex-wrap:wrap;gap:12px;padding-block:12px}.brand{font-size:20px}.brand-mark{width:44px;height:44px;border-radius:15px}.clinic-links{width:100%;justify-content:flex-start;gap:6px;padding-top:10px;border-top:2px solid #e8bc38}.clinic-links a{font-size:15px;padding-inline:7px}.clinic-links .nav-cta{min-height:48px;padding:8px 12px;font-size:15px}main{padding:32px 16px 52px}.footer-inner{align-items:flex-start;flex-direction:column}}
</style><a class="skip-link" href="#main-content">Skip to main content</a><header class="clinic-nav"><nav class="clinic-nav-inner" aria-label="Main navigation">""" + BRAND_HTML + """<span class="clinic-links"><a href="/">Clinic</a><a href="/visit">Your visit</a><a href="/insights">Insights</a><a href="/dashboard" aria-current="page">Dashboard</a><a class="nav-cta" href="/#assistant">Ask a question <span aria-hidden="true">↗</span></a></span></nav></header>"""
    page = page.replace("<main>", clinic_ui + '<main id="main-content">', 1)
    return page.replace("</main>", "</main>" + SITE_FOOTER, 1)

@app.get("/providers")
def providers():
    return jsonify(list(assistant.available()))

def _status_page(title, heading, message, code=200):
    tpl = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        + FAVICON + f'<title>{title} | Smile Nest Dental</title>' + _clinic_styles() +
        '</head><body><header class="site-header"><div class="wrap header-inner">' + BRAND_HTML +
        '<nav class="site-nav" aria-label="Main navigation"><a href="/">Clinic</a><a href="/insights">Insights</a><a href="/dashboard">Dashboard</a></nav></div></header>'
        '<main class="wrap"><section class="status-card"><div class="eyebrow"><span class="eyebrow-dot"></span> Feedback</div>'
        '<h1>{{ heading }}</h1><p>{{ message }}</p>'
        '<a class="button-primary" href="/">Back to clinic</a></section></main>' + SITE_FOOTER + '</body></html>'
    )
    return render_template_string(tpl, heading=heading, message=message), code

@app.post("/complaint")
def complaint():
    values = [request.form.get(k, "").strip()[:500] for k in ("name", "phone", "message")]
    wants_json = request.accept_mimetypes.best == "application/json"
    if not all(values):
        if wants_json:
            return jsonify(ok=False, message="Please fill in every field."), 400
        return _status_page("Missing details", "Please fill in every field", "Go back and enter your name, phone number, and message before submitting.", 400)
    with db() as c:
        c.execute("insert into inbox(name,phone,message) values(?,?,?)", values)
    if wants_json:
        return jsonify(ok=True, message="Saved for the clinic team. Thank you for your feedback.")
    return _status_page("Feedback saved", "Saved for the clinic team", "Thank you for sharing your note with Smile Nest Dental.")

@app.get("/inbox")
def inbox():
    pw = os.getenv("ADMIN_PASSWORD")
    if not pw or not request.authorization or request.authorization.password != pw:
        return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="inbox"'})
    with db() as c:
        rows = c.execute("select at, name, phone, message from inbox order by at desc").fetchall()
    tpl = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        + FAVICON + '<title>Inbox | Smile Nest Dental</title>' + _clinic_styles() +
        '</head><body><header class="site-header"><div class="wrap header-inner">' + BRAND_HTML +
        '<nav class="site-nav" aria-label="Main navigation"><a href="/">Clinic</a><a href="/insights">Insights</a><a href="/dashboard">Dashboard</a></nav></div></header>'
        '<main class="wrap insights-main"><div class="insights-intro"><div class="eyebrow"><span class="eyebrow-dot"></span> Admin</div>'
        '<h1>Feedback inbox</h1><p class="insights-note" style="margin-top:8px">{{ rows|length }} message{{ "" if rows|length == 1 else "s" }} saved in the demo database.</p></div>'
        '<section class="insights-card">{% if rows %}<table class="inbox-table"><thead><tr><th>Time</th><th>Name</th><th>Phone</th><th>Message</th></tr></thead><tbody>'
        '{% for at, name, phone, message in rows %}<tr><td class="inbox-meta">{{ at }}</td><td>{{ name }}</td><td class="inbox-meta">{{ phone }}</td><td>{{ message }}</td></tr>{% endfor %}'
        '</tbody></table>{% else %}<p style="margin:0;color:var(--muted)">No messages yet.</p>{% endif %}</section></main>' + SITE_FOOTER + '</body></html>'
    )
    return render_template_string(tpl, rows=rows)

if __name__ == "__main__":
    app.run(port=5000)
