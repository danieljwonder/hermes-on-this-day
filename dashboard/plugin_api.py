"""Read-only anniversary browser. Dates are calendar dates, never fixed offsets."""
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta
from functools import lru_cache
from time import time
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from hermes_constants import get_hermes_home

router = APIRouter()
HOME = Path(get_hermes_home()).resolve()
HEADER = re.compile(r'^## (\w+) _([^_\n]+)_(?:[ \t]+`[^`\n]*`)?[ \t]*\r?$', re.M)


def clean(text):
    if not isinstance(text, str):
        return ''
    text = text.split('<memory-context>')[0].split('<!-- hermes-plugin-sections:start')[0].strip()
    if text.startswith(('[System', '[Async', '[Background', '[Subagent', '[Scheduled', '[Delivery', '<system', '[Tool')):
        return ''
    return text


@lru_cache(maxsize=128)
def excerpt(lines):
    # Frequency-based extractive summarisation. Never invent an outcome.
    parts = [s.strip()[:240] for s in re.split(r'\n+|(?<=[.!?])\s+', '\n'.join(lines)[:16000]) if s.strip()]
    words = [set(re.findall(r'\w{4,}', s.lower())) for s in parts]
    freq = Counter(w for group in words for w in group)
    i = max(range(len(parts)), key=lambda n: sum(freq[w] for w in words[n]) / (1 + len(words[n]))**0.7)
    return parts[i]


def archive_files(home):
    root = home / 'imports' / 'chatgpt-derived' / 'conversations-md'
    if root.resolve() != root or not root.is_dir():
        raise ValueError
    return [p for p in root.rglob('*.md') if p.resolve() == p and p.is_file()]


def parse(p):
    raw = p.read_text(encoding='utf8')
    marks = list(HEADER.finditer(raw))
    for i, mark in enumerate(marks):
        role, stamp = mark.groups()
        role = role.lower()
        if role not in ('user', 'assistant'):
            continue
        try:
            t = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        except ValueError:
            continue
        if t.tzinfo:
            yield t, role, raw[mark.end():marks[i+1].start() if i+1 < len(marks) else None]


def archived_day(paths, day, zone):
    # Export snapshots can have different assistant timestamps or model tags.
    # Prefer the most complete snapshot, never splice two replies together.
    best = {}
    for p in sorted(paths):
        if p.resolve() != p:
            raise ValueError
        with p.open(encoding='utf8') as f:
            intro = f.read(8192).split('\n## ', 1)[0]
        title = next((s[2:].strip() for s in intro.splitlines() if s.startswith('# ')), '')
        turns = []
        for t, role, body in parse(p):
            if t.astimezone(zone).date() != day:
                continue
            text = re.sub(r'\[attachment: [^\]\n]+\]', '[attachment]', clean(body))
            if role == 'assistant' and re.fullmatch(r'(?:browser\.)?search\(.*\)', text, re.S):
                continue
            if text and not text.startswith(('[model_editable_context:', '[reasoning:', '[tool_call:')):
                turns.append((t, role, text))
        prompts = [(t, text) for t, role, text in turns if role == 'user']
        if not prompts:
            continue
        score = len(prompts), len(turns), sum(len(text) for _, _, text in turns)
        key = prompts[0]
        if key not in best or score > best[key][0]:
            best[key] = score, p, title, turns
    for key in sorted(best):
        yield best[key][1:]


@lru_cache(maxsize=2)
def archive_index(home, zone, revision):
    index = {}
    for p in archive_files(home):
        for t, role, _ in parse(p):
            if role == 'user':
                index.setdefault(t.astimezone(zone).date(), set()).add(p)
    return index


def history(home, anchor, zone, archive, detail):
    index = archive_index(home, zone, int(time() // 3600)) if archive else {}
    groups = []
    with closing(sqlite3.connect((home / 'state.db').as_uri()+'?mode=ro', uri=True)) as db:
        db.execute('pragma query_only=on')
        db.execute('begin')
        first = db.execute('select min(started_at) from sessions where started_at>0').fetchone()[0]
        floor = min([anchor.year, datetime.fromtimestamp(first, zone).year if first else anchor.year] + [d.year for d in index])
        for year in range(anchor.year-1, max(floor, 1970)-1, -1):
            try:
                day = anchor.replace(year=year)
            except ValueError:
                continue
            start = datetime.combine(day, datetime.min.time(), zone)
            bounds = start.timestamp(), (start+timedelta(days=1)).timestamp()
            if detail and not detail.startswith(str(year)+":"):
                continue
            chats = {}
            seen = set()

            def add(key, src, title, stamp, role, text):
                text = clean(text)
                if not text or (src, stamp, role, text) in seen:
                    return
                seen.add((src, stamp, role, text))
                chat = chats.setdefault(key, dict(source=src, title=clean(title)[:110], turns=[]))
                chat['turns'].append(dict(time=datetime.fromtimestamp(stamp, zone).strftime('%H:%M'), role=role, text=text))

            for sid, src, title, stamp, role, text in db.execute("""
                select s.id,s.source,s.title,m.timestamp,m.role,m.content
                from sessions s cross join messages m on s.id=m.session_id
                where m.timestamp>=? and m.timestamp<? and m.role in ('user','assistant')
                and not coalesce(m._compressed_summary,0) and not coalesce(s.hidden,0)
                and s.source not in ('cron','subagent','oneshot','system')
                order by m.timestamp,m.id""", bounds):
                add(sid, src, title, stamp, role, text)
            for p, title, turns in archived_day(index.get(day, ()), day, zone):
                for t, role, text in turns:
                    add(p, 'ChatGPT', title, t.timestamp(), role, text)
            cards = []
            for chat in chats.values():
                turns = chat.pop('turns')
                prompts = [m['text'] for m in turns if m['role']=='user']
                if not prompts:
                    continue
                chat['title'] = chat['title'] or prompts[0][:90]
                chat.update(time=turns[0]['time'], highlight=excerpt(tuple(s[:500] for s in prompts[:32])))
                if detail == f'{year}:{len(cards)}':
                    return dict(turns=turns)
                cards.append(chat)
            if cards:
                groups.append(dict(year=year, cards=cards))
    if detail:
        raise HTTPException(404)
    return dict(groups=groups)


@router.get('/day')
def day(anchor: date, tz: str, detail: str = ''):
    if Path(get_hermes_home()).resolve() != HOME:
        raise HTTPException(403)
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(400) from None
    if not 1970 <= anchor.year <= datetime.now(zone).year + 1:
        raise HTTPException(400)
    try:
        flag = HOME / 'on-this-day' / 'include-chatgpt'
        data = history(HOME, anchor, zone, flag.is_file(), detail)
    except (OSError, ValueError, sqlite3.Error, OverflowError):
        raise HTTPException(503, 'History unavailable') from None
    return JSONResponse(data, headers={'Cache-Control': 'private, no-store'})
