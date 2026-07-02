# JobFlow — Job Application Tracker

Track your job applications from applied to offer. Never lose track of an opportunity again.

## Features

- **Track applications** — company, role, salary, deadline, notes
- **Stage pipeline** — Applied → Screening → Interview → Offer → Rejected
- **Filter & search** — by company, role, status, date range
- **Statistics dashboard** — response rate, offer rate, avg time to hire
- **CSV export** — full data export for spreadsheet analysis
- **Reminder system** — follow-up reminders based on application date

## Quick Start

```bash
cd jobtracker
pip install -r requirements.txt
python app.py init
python app.py add "Google" "Software Engineer" --salary "Rp 15-20 jt" --link "https://careers.google.com/jobs/123"
python app.py list
python app.py status 1 interview
python app.py stats
python app.py export --format csv
```

## Commands

| Command | Description |
|---------|-------------|
| `python app.py init` | Initialize database |
| `python app.py add <company> <role>` | Add new application |
| `python app.py list` | List all applications |
| `python app.py list --status applied` | Filter by status |
| `python app.py status <id> <new_status>` | Update status |
| `python app.py update <id> --salary "..."` | Update details |
| `python app.py delete <id>` | Delete application |
| `python app.py stats` | Show statistics |
| `python app.py export --format csv` | Export to CSV |
| `python app.py reminder` | Show follow-up reminders |

## Pipeline Stages

```
Applied → Screening → Interview → Technical → Offer → Accepted
                          ↘ Rejected ↗
```

## Tech Stack

`Python` `SQLite` `Click CLI`

---

*Built with Python — track your career one application at a time.*
