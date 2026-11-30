"""Standalone GWE ESPORTS lobby generator (Flask + SQLite)."""
import os
import sqlite3
from datetime import datetime, timezone
from flask import Flask, jsonify, request, render_template, send_from_directory
from team_extractor import extract_teams, find_duplicates

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('GWE_DB_PATH', os.path.join(ROOT, 'gwe_lobby.db'))

LOBBY_TYPES = {
    'B2B3': 'B2B 3 MAPS',
    'B2B4': 'B2B 4 MAPS',
    'B2B6': 'B2B 6 MAPS'
}

PERMANENT_CHANNELS = [
    {'name': 'MAIN', 'url': 'https://whatsapp.com/channel/0029Vb6HUx4FnSz3UeuKme3R'},
    {'name': 'MINI', 'url': 'https://whatsapp.com/channel/0029VbDxzYHIt5s0wbIZ8J2x'},
    {'name': 'TEAM FINDING', 'url': 'https://whatsapp.com/channel/0029VbDxzYHIt5s0wbIZ8J2x'},
    {'name': 'EXP TOURNAMENT', 'url': 'https://whatsapp.com/channel/0029Vb939uj2kNFuB6NJZ93A'},
]

PERMANENT_SOCIALS = [
    {'name': '📸 INSTAGRAM', 'url': 'https://www.instagram.com/grindwith_exp'},
    {'name': '▶️ YOUTUBE', 'url': 'https://youtube.com/@exp_org'},
]

app = Flask(__name__)


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lobby_type TEXT NOT NULL,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            sort_order INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )''')

        con.execute(
            'CREATE INDEX IF NOT EXISTS idx_channels_type_order '
            'ON channels(lobby_type, sort_order)'
        )


def error(message, status=400, **extra):
    return jsonify({'error': message, **extra}), status


def channel_dict(row):
    return {
        'id': str(row['id']),
        'lobby_type': row['lobby_type'],
        'name': row['name'],
        'url': row['url'],
        'enabled': bool(row['enabled']),
        'order': row['sort_order']
    }


def valid_url(value):
    from urllib.parse import urlparse
    parsed = urlparse(value or '')
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


@app.get('/')
def home():
    return render_template('index.html')


# PWA manifest
@app.get('/manifest.webmanifest')
def pwa_manifest():
    return send_from_directory(
        ROOT,
        'manifest.webmanifest',
        mimetype='application/manifest+json'
    )


# PWA service worker
@app.get('/service-worker.js')
def service_worker():
    response = send_from_directory(
        ROOT,
        'service-worker.js',
        mimetype='application/javascript'
    )
    response.headers['Service-Worker-Allowed'] = '/'
    response.headers['Cache-Control'] = 'no-cache'
    return response


@app.get('/api/channels')
def list_channels():
    lt = request.args.get('lobby_type')

    if lt and lt not in LOBBY_TYPES:
        return error('Invalid lobby_type')

    sql = 'SELECT * FROM channels'
    params = []
    clauses = []

    if lt:
        clauses.append('lobby_type=?')
        params.append(lt)

    if request.args.get('enabled') == '1':
        clauses.append('enabled=1')

    if clauses:
        sql += ' WHERE ' + ' AND '.join(clauses)

    sql += ' ORDER BY lobby_type, sort_order, id'

    with connect() as con:
        return jsonify([
            channel_dict(r) for r in con.execute(sql, params)
        ])


@app.post('/api/channels')
def add_channel():
    d = request.get_json(silent=True) or {}

    lt = d.get('lobby_type')
    name = str(d.get('name') or '').strip()
    url = str(d.get('url') or '').strip()

    if lt not in LOBBY_TYPES:
        return error('Invalid lobby_type')

    if not name:
        return error('Channel name is required')

    if not valid_url(url):
        return error('Channel URL must start with http:// or https://')

    with connect() as con:
        order = con.execute(
            'SELECT COALESCE(MAX(sort_order),-1)+1 '
            'FROM channels WHERE lobby_type=?',
            (lt,)
        ).fetchone()[0]

        cur = con.execute(
            '''INSERT INTO channels
            (lobby_type,name,url,enabled,sort_order,created_at)
            VALUES(?,?,?,?,?,?)''',
            (
                lt, name, url, 1, order,
                datetime.now(timezone.utc).isoformat()
            )
        )

        row = con.execute(
            'SELECT * FROM channels WHERE id=?',
            (cur.lastrowid,)
        ).fetchone()

        return jsonify(channel_dict(row)), 201


def get_channel_id(cid):
    try:
        return int(cid)
    except (TypeError, ValueError):
        return None


@app.put('/api/channels/<cid>')
def update_channel(cid):
    ident = get_channel_id(cid)
    d = request.get_json(silent=True) or {}

    if ident is None:
        return error('Channel not found', 404)

    with connect() as con:
        cur = con.execute(
            'SELECT * FROM channels WHERE id=?',
            (ident,)
        ).fetchone()

        if not cur:
            return error('Channel not found', 404)

        lt = d.get('lobby_type', cur['lobby_type'])
        name = str(d.get('name', cur['name'])).strip()
        url = str(d.get('url', cur['url'])).strip()

        if lt not in LOBBY_TYPES:
            return error('Invalid lobby_type')

        if not name:
            return error('Channel name is required')

        if not valid_url(url):
            return error('Channel URL must start with http:// or https://')

        enabled = int(bool(d.get('enabled', cur['enabled'])))
        order = cur['sort_order']

        if lt != cur['lobby_type']:
            order = con.execute(
                'SELECT COALESCE(MAX(sort_order),-1)+1 '
                'FROM channels WHERE lobby_type=?',
                (lt,)
            ).fetchone()[0]

        con.execute(
            '''UPDATE channels
            SET lobby_type=?,name=?,url=?,enabled=?,sort_order=?
            WHERE id=?''',
            (lt, name, url, enabled, order, ident)
        )

        return jsonify(channel_dict(
            con.execute(
                'SELECT * FROM channels WHERE id=?',
                (ident,)
            ).fetchone()
        ))


@app.delete('/api/channels/<cid>')
def delete_channel(cid):
    ident = get_channel_id(cid)

    if ident is None:
        return error('Channel not found', 404)

    with connect() as con:
        cur = con.execute(
            'DELETE FROM channels WHERE id=?',
            (ident,)
        )

        if not cur.rowcount:
            return error('Channel not found', 404)

    return jsonify({'ok': True})


@app.post('/api/channels/reorder')
def reorder_channels():
    d = request.get_json(silent=True) or {}
    lt, ids = d.get('lobby_type'), d.get('ids')

    if lt not in LOBBY_TYPES or not isinstance(ids, list) or not ids:
        return error('Invalid payload')

    try:
        ids = [int(x) for x in ids]
    except (TypeError, ValueError):
        return error('Invalid channel IDs')

    if len(set(ids)) != len(ids):
        return error('Duplicate channel IDs')

    with connect() as con:
        found = con.execute(
            f"SELECT id FROM channels WHERE lobby_type=? "
            f"AND id IN ({','.join('?' for _ in ids)})",
            [lt, *ids]
        ).fetchall()

        if len(found) != len(ids):
            return error(
                'All channels must belong to the selected lobby type'
            )

        con.executemany(
            'UPDATE channels SET sort_order=? WHERE id=?',
            [(i, cid) for i, cid in enumerate(ids)]
        )

    return jsonify({'ok': True})


@app.post('/api/teams/extract')
def extract_endpoint():
    d = request.get_json(silent=True) or {}
    raw = d.get('text')

    if not isinstance(raw, str) or not raw.strip():
        return error('Paste some team names or WhatsApp messages first')

    if len(raw) > 200_000:
        return error('Pasted text is too large', 413)

    result = extract_teams(raw)

    return jsonify({
        **result,
        'count': len(result['teams']),
        'duplicates': find_duplicates(result['teams'])
    })


@app.post('/api/lobbies/generate')
def generate_lobbies():
    d = request.get_json(silent=True) or {}
    lt = d.get('lobby_type')

    if lt not in LOBBY_TYPES:
        return error('Invalid lobby_type')

    raw_teams = d.get('teams')

    if not isinstance(raw_teams, list) or any(
        not isinstance(t, str) for t in raw_teams
    ):
        return error('teams must be a list of team-name strings')

    teams = [t.strip() for t in raw_teams if t and t.strip()]

    if not teams:
        return error('Add at least one team')

    try:
        size = int(d.get('teams_per_lobby', 12))
    except (TypeError, ValueError):
        return error('teams_per_lobby must be a number')

    if not 1 <= size <= 100:
        return error('teams_per_lobby must be between 1 and 100')

    groups = [
        teams[i:i + size]
        for i in range(0, len(teams), size)
    ]

    with connect() as con:
        custom_channels = [
            channel_dict(r)
            for r in con.execute(
                'SELECT * FROM channels WHERE lobby_type=? '
                'AND enabled=1 ORDER BY sort_order,id',
                (lt,)
            )
        ]

    must_join = [
        {
            'name': c['name'],
            'url': c['url'],
            'permanent': True
        }
        for c in PERMANENT_CHANNELS
    ] + [
        {
            'name': c['name'],
            'url': c['url'],
            'permanent': False
        }
        for c in custom_channels
    ]

    lobbies = [
        {'number': i + 1, 'teams': group}
        for i, group in enumerate(groups)
    ]

    return jsonify({
        'org': str(d.get('org') or 'GRIND WITH EXP 🇮🇳').strip(),
        'lobby_type': lt,
        'lobby_label': LOBBY_TYPES[lt],
        'teams_per_lobby': size,
        'must_join_channels': must_join,
        'social_links': PERMANENT_SOCIALS,
        'lobbies': lobbies
    })


init_db()

if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=int(os.environ.get('PORT', '5000')),
        debug=False
    )
