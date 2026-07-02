"""
JobFlow — Job Application Tracker CLI
Track your job applications from applied to offer.
"""
import os
import sys
import csv
import click
from datetime import datetime, timedelta
from tabulate import tabulate
from colorama import init as colorama_init
try:
    from colorama import Fore, Style
    colorama_init(autoreset=True)
except ImportError:
    class Dummy:
        RED = GREEN = YELLOW = CYAN = MAGENTA = WHITE = BRIGHT = RESET_ALL = ''
    Fore = Style = Dummy()
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///jobflow.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ── Model ────────────────────────────────────────────────────────────────
class Application(db.Model):
    __tablename__ = 'applications'
    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(200), nullable=False)
    link = db.Column(db.String(500), default='')
    status = db.Column(db.String(50), default='Applied')
    salary = db.Column(db.String(100), default='')
    location = db.Column(db.String(200), default='')
    notes = db.Column(db.Text, default='')
    applied_date = db.Column(db.Date, default=datetime.utcnow().date)
    follow_up_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    VALID_STATUSES = [
        'Applied', 'Screening', 'Interview', 'Technical',
        'Offer', 'Accepted', 'Rejected'
    ]

    def __repr__(self):
        return f'<Application {self.id}: {self.company} — {self.role}>'

    def age_days(self):
        if self.applied_date:
            return (datetime.utcnow().date() - self.applied_date).days
        return 0

    def to_dict(self):
        return {
            'id': self.id, 'company': self.company, 'role': self.role,
            'link': self.link, 'status': self.status, 'salary': self.salary,
            'location': self.location, 'notes': self.notes,
            'applied_date': self.applied_date.isoformat() if self.applied_date else '',
            'follow_up_date': self.follow_up_date.isoformat() if self.follow_up_date else '',
            'age_days': self.age_days(),
            'created_at': self.created_at.isoformat(),
        }


# ── CLI Commands ──────────────────────────────────────────────────────
@click.group()
def cli():
    """JobFlow — Track your job applications."""
    pass


@cli.command()
def init():
    """Initialize the database."""
    db.create_all()
    click.echo(f'{Fore.GREEN}✓ Database initialized. Run `python app.py add` to add your first application.{Style.RESET_ALL}')


@cli.command()
@click.argument('company')
@click.argument('role')
@click.option('--link', '-l', default='', help='Job posting URL')
@click.option('--salary', '-s', default='', help='Salary range (e.g. Rp 10-15jt)')
@click.option('--location', '-L', default='Remote', help='Job location')
@click.option('--status', '-S', default='Applied', type=click.Choice(Application.VALID_STATUSES))
@click.option('--notes', '-n', default='', help='Additional notes')
def add(company, role, link, salary, location, status, notes):
    """Add a new job application."""
    with app.app_context():
        app_ = Application(
            company=company, role=role, link=link, salary=salary,
            location=location, status=status, notes=notes
        )
        db.session.add(app_)
        db.session.commit()
        click.echo(f'{Fore.GREEN}✓ Added [{app_.id}] {company} — {role} ({status}){Style.RESET_ALL}')


@cli.command()
@click.option('--status', '-S', help='Filter by status')
@click.option('--search', '-q', help='Search company or role')
@click.option('--sort', '-s', default='-applied_date', help='Sort field (use - for desc)')
def list(status, search, sort):
    """List all applications."""
    with app.app_context():
        q = Application.query
        if status:
            q = q.filter_by(status=status)
        if search:
            q = q.filter(
                db.or_(
                    Application.company.ilike(f'%{search}%'),
                    Application.role.ilike(f'%{search}%')
                )
            )
        sort_field = sort.lstrip('-')
        sort_dir = db.desc if sort.startswith('-') else db.asc
        apps = q.order_by(sort_dir(getattr(Application, sort_field)).all()

        if not apps:
            click.echo(f'{Fore.YELLOW}No applications found.{Style.RESET_ALL}')
            return

        headers = ['ID', 'Company', 'Role', 'Status', 'Salary', 'Location', 'Age']
        rows = [
            [a.id, a.company, a.role, a.status, a.salary, a.location, f'{a.age_days()}d']
            for a in apps
        ]
        click.echo(tabulate(rows, headers=headers, tablefmt='grid'))


@cli.command()
@click.argument('app_id', type=int)
@click.argument('new_status', type=click.Choice(Application.VALID_STATUSES))
def status(app_id, new_status):
    """Update application status."""
    with app.app_context():
        app_ = db.session.get(Application, app_id)
        if not app_:
            click.echo(f'{Fore.RED}✗ Application {app_id} not found.{Style.RESET_ALL}')
            return
        old = app_.status
        app_.status = new_status
        db.session.commit()
        click.echo(f'{Fore.GREEN}✓ [{app_id}] {app_.company} — {old} → {Fore.CYAN}{new_status}{Style.RESET_ALL}')


@cli.command()
@click.argument('app_id', type=int)
@click.option('--company', '-c', help='Company name')
@click.option('--role', '-r', help='Role title')
@click.option('--salary', '-s', help='Salary range')
@click.option('--location', '-L', help='Location')
@click.option('--notes', '-n', help='Notes')
@click.option('--follow-up', '-f', help='Follow-up date (YYYY-MM-DD)')
def update(app_id, company, role, salary, location, notes, follow_up):
    """Update application details."""
    with app.app_context():
        app_ = db.session.get(Application, app_id)
        if not app_:
            click.echo(f'{Fore.RED}✗ Application {app_id} not found.{Style.RESET_ALL}')
            return
        if company: app_.company = company
        if role: app_.role = role
        if salary: app_.salary = salary
        if location: app_.location = location
        if notes is not None: app_.notes = notes
        if follow_up:
            app_.follow_up_date = datetime.strptime(follow_up, '%Y-%m-%d').date()
        db.session.commit()
        click.echo(f'{Fore.GREEN}✓ Updated [{app_id}] {app_.company}{Style.RESET_ALL}')


@cli.command()
@click.argument('app_id', type=int)
def delete(app_id):
    """Delete an application."""
    with app.app_context():
        app_ = db.session.get(Application, app_id)
        if not app_:
            click.echo(f'{Fore.RED}✗ Application {app_id} not found.{Style.RESET_ALL}')
            return
        name = f'{app_.company} — {app_.role}'
        db.session.delete(app_)
        db.session.commit()
        click.echo(f'{Fore.YELLOW}✗ Deleted [{app_id}] {name}{Style.RESET_ALL}')


@cli.command()
def stats():
    """Show application statistics."""
    with app.app_context():
        apps = Application.query.all()
        if not apps:
            click.echo(f'{Fore.YELLOW}No applications yet. Run `add` to get started.{Style.RESET_ALL}')
            return

        total = len(apps)
        statuses = {}
        for a in apps:
            statuses[a.status] = statuses.get(a.status, 0) + 1

        responded = sum(1 for s in statuses if s not in ('Applied', 'Screening'))
        response_rate = round(responded / total * 100, 1) if total else 0
        offers = sum(1 for s in statuses if s in ('Offer', 'Accepted'))

        total_age = sum(a.age_days() for a in apps)
        avg_age = round(total_age / total, 1) if total else 0

        click.echo(f'\n{Fore.CYAN}─── JobFlow Statistics ───{Style.RESET_ALL}\n')
        click.echo(f'  Total Applications:  {Fore.WHITE}{total}')
        click.echo(f'  Response Rate:        {Fore.YELLOW}{response_rate}%')
        click.echo(f'  Offer Rate:          {Fore.GREEN}{offers} ({round(offer_rate(total)*100 if total else 0}%')
        click.echo(f'  Avg Days to Hire:    {Fore.WHITE}{avg_age} days')
        click.echo(f'\n  {Fore.WHITE}Pipeline:{Style.RESET_ALL}')
        for s in Application.VALID_STATUSES:
            count = statuses.get(s, 0)
            bar = '█' * count + '─' * max(0, 10 - count)
            color = getattr(Fore, status_color(s), Fore.WHITE)
            click.echo(f'  {s:<15} {color}{bar} {count}')
        click.echo()


def offer_rate(total):
    apps = Application.query.filter(
        Application.status.in_(['Offer', 'Accepted', 'Rejected']
    ).all()
    if not apps:
        return 0
    return sum(1 for a in apps if a.status in ['Offer', 'Accepted']) / len(apps) * 100


def status_color(status):
    colors = {
        'Applied': 'WHITE', 'Screening': 'CYAN', 'Interview': 'YELLOW',
        'Technical': 'MAGENTA', 'Offer': 'GREEN', 'Accepted': 'GREEN', 'Rejected': 'RED'
    }
    return colors.get(status, 'WHITE')


@cli.command()
@click.option('--format', '-f', default='csv', type=click.Choice(['csv', 'json']))
def export(format):
    """Export all applications."""
    with app.app_context():
        apps = Application.query.order_by(Application.applied_date.desc()).all()
        if not apps:
            click.echo(f'{Fore.YELLOW}No applications to export.{Style.RESET_ALL}')
            return

        if format == 'csv':
            filename = 'jobflow_export.csv'
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'id', 'company', 'role', 'status', 'salary',
                    'location', 'link', 'notes', 'applied_date', 'age_days'
                ])
                writer.writeheader()
                for a in apps:
                    writer.writerow(a.to_dict())
            click.echo(f'{Fore.GREEN}✓ Exported {len(apps)} applications to {filename}{Style.RESET_ALL}')
        else:
            data = [a.to_dict() for a in apps]
            click.echo_json(data)


@cli.command()
def reminder():
    """Show applications due for follow-up."""
    with app.app_context():
        today = datetime.utcnow().date()
        overdue = Application.query.filter(
            Application.follow_up_date != None,
            Application.follow_up_date <= today,
            Application.status.notin_(['Accepted', 'Rejected'])
        ).all()
        due_soon = Application.query.filter(
            Application.follow_up_date != None,
            Application.follow_up_date.between(today, today + timedelta(days=3),
            Application.status.notin_(['Accepted', 'Rejected'])
        ).all()

        if overdue:
            click.echo(f'{Fore.RED}─── Overdue ({len(overdue}) ───{Style.RESET_ALL}')
            for a in overdue:
                days = (today - a.follow_up_date).days
                click.echo(f'  [{a.id}] {a.company} — {a.role} ({days}d overdue)')
        if due_soon:
            click.echo(f'{Fore.YELLOW}─── Due Soon ({len(due_soon)}) ───{Style.RESET_ALL}')
            for a in due_soon:
                days = (a.follow_up_date - today).days
                click.echo(f'  [{a.id}] {a.company} — {a.role} (in {days}d)')
        if not overdue and not due_soon:
            click.echo(f'{Fore.GREEN}✓ No follow-ups due.{Style.RESET_ALL}')


# ── Web Server ────────────────────────────────────────────────────────
@app.route('/')
def index():
    apps = Application.query.order_by(Application.applied_date.desc()).all()
    return jsonify([a.to_dict() for a in apps])


@app.route('/stats')
def stats_api():
    with app.app_context():
        apps = Application.query.all()
        total = len(apps)
        if total == 0:
            return jsonify({'total': 0})
        statuses = {}
        for a in apps:
            statuses[a.status] = statuses.get(a.status, 0) + 1
        return jsonify({
            'total': total,
            'statuses': statuses,
            'response_rate': sum(1 for s in statuses if s not in ('Applied', 'Screening')) / total * 100,
            'offer_rate': sum(1 for s in statuses if s in ('Offer', 'Accepted')) / total * 100,
        })


if __name__ == '__main__':
    if len(sys.argv) == 1 or sys.argv[1] == 'serve':
        db.create_all()
        app.run(debug=True, port=5000)
    else:
        cli()
