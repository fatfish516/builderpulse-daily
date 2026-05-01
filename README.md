# BuilderPulse Daily Email

自动抓取 [BuilderPulse/BuilderPulse](https://github.com/BuilderPulse/BuilderPulse) 仓库的中文日报，每天自动发送到 QQ 邮箱。

## 定时规则

每天上午 9:00 (UTC+8) 自动执行。

也可手动触发：`Actions` → `BuilderPulse Daily Email` → `Run workflow`

## 配置

在本仓库 `Settings → Secrets and variables → Actions` 中设置：

| Secret | 说明 |
|--------|------|
| `QQ_SMTP_PASSWORD` | QQ 邮箱授权码 |
| `TO_EMAIL` | 收件人邮箱（可选，默认 524991802@qq.com） |
