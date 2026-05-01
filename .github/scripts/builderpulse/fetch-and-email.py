#!/usr/bin/env python3
"""
BuilderPulse 中文日报抓取 + 邮件推送 (GitHub Actions 版)
从 GitHub 拉取最新中文 BuilderPulse 日报，发送到 QQ 邮箱。
"""
import os
import sys
import json
import smtplib
import datetime
import subprocess
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

REPO = "BuilderPulse/BuilderPulse"
BASE_PATH = "zh/2026"
API_BASE = f"https://api.github.com/repos/{REPO}/contents/{BASE_PATH}"

SMTP_HOST = "smtp.qq.com"
SMTP_PORT = 465
SMTP_USER = "524991802@qq.com"
SMTP_PASS = os.environ.get("SMTP_PASSWORD", "")
TO_EMAIL = os.environ.get("TO_EMAIL", "524991802@qq.com")


def fetch_file(fname):
    """Fetch a single markdown file from GitHub API."""
    api_url = f"{API_BASE}/{fname}"
    cmd = [
        "curl", "-sL", "--connect-timeout", "15", "--max-time", "60",
        "-H", "Accept: application/vnd.github.v3.raw",
        api_url
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if result.returncode == 0 and len(result.stdout) > 100:
        return result.stdout
    return None


def send_email(subject, body_text, body_html):
    if not SMTP_PASS:
        print("[builderpulse] ERROR: SMTP_PASSWORD env var not set")
        sys.exit(1)

    msg = MIMEMultipart("alternative")
    msg["From"] = SMTP_USER
    msg["To"] = TO_EMAIL
    msg["Subject"] = Header(subject, "utf-8")
    msg.attach(MIMEText(body_text, "plain", "utf-8"))
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, [TO_EMAIL], msg.as_string())

    print(f"[builderpulse] email sent to {TO_EMAIL}")


def md_to_html(md_content):
    """Simple markdown to HTML for email."""
    import re
    lines = md_content.split("\n")
    html_lines = []
    in_list = False
    in_code = False

    for line in lines:
        if line.strip().startswith("```"):
            if in_code:
                html_lines.append("</code></pre>")
                in_code = False
            else:
                html_lines.append('<pre style="background:#f5f5f5;padding:12px;border-radius:6px;overflow-x:auto;font-size:13px;"><code>')
                in_code = True
            continue
        if in_code:
            html_lines.append(line.replace("<", "&lt;").replace(">", "&gt;"))
            continue

        if line.startswith("### "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h3 style="color:#333;margin-top:20px;">{line[4:].strip()}</h3>')
        elif line.startswith("## "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h2 style="color:#222;margin-top:24px;border-bottom:1px solid #eee;padding-bottom:6px;">{line[3:].strip()}</h2>')
        elif line.startswith("# "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f'<h1 style="color:#111;">{line[2:].strip()}</h1>')
        elif re.match(r"^\s*[-*]\s", line):
            if not in_list:
                html_lines.append('<ul style="padding-left:20px;line-height:1.8;">')
                in_list = True
            item = re.sub(r"^\s*[-*]\s", "", line)
            item = re.sub(r"\*\*(.+?)\*\*", r'<strong>\1</strong>', item)
            item = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', item)
            html_lines.append(f"<li>{item}</li>")
        elif re.match(r"^\s*\d+\.\s", line):
            if not in_list:
                html_lines.append('<ol style="padding-left:20px;line-height:1.8;">')
                in_list = True
            item = re.sub(r"^\s*\d+\.\s", "", line)
            item = re.sub(r"\*\*(.+?)\*\*", r'<strong>\1</strong>', item)
            item = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', item)
            html_lines.append(f"<li>{item}</li>")
        elif line.strip() == "":
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append("<br>")
        else:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            text = re.sub(r"\*\*(.+?)\*\*", r'<strong>\1</strong>', line)
            text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
            html_lines.append(f"<p style='line-height:1.8;'>{text}</p>")

    if in_list:
        html_lines.append("</ul>")

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:700px;margin:0 auto;padding:20px;color:#333;font-size:15px;">
{"".join(html_lines)}
<hr style="margin-top:30px;border:none;border-top:1px solid #eee;">
<p style="font-size:12px;color:#999;text-align:center;">
BuilderPulse 中文日报 | 来源: github.com/BuilderPulse/BuilderPulse | 由 GitHub Actions 自动推送
</p>
</body></html>"""


def main():
    target_date = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
    fname = f"{target_date}.md"

    print(f"[builderpulse] fetching {fname} from GitHub API...")
    content = fetch_file(fname)

    if not content:
        print(f"[builderpulse] {fname} not found, trying yesterday...")
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        fname = f"{yesterday}.md"
        content = fetch_file(fname)
        target_date = yesterday

    if not content:
        print("[builderpulse] FAILED: no report available")
        sys.exit(1)

    title_line = ""
    for line in content.split("\n"):
        if line.startswith("#"):
            title_line = line.lstrip("# ").strip()
            break

    subject = f"BuilderPulse 中文日报 {target_date} | {title_line[:50]}"
    html_body = md_to_html(content)

    send_email(subject, content[:500], html_body)
    print(f"[builderpulse] done for {target_date}")


if __name__ == "__main__":
    main()
