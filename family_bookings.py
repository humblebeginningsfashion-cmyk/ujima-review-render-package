import hashlib
import secrets
import sqlite3
from http.cookies import SimpleCookie

def identity(headers):
    cookie=SimpleCookie(headers.get('Cookie','')).get('ujima_family')
    token=cookie.value if cookie and len(cookie.value)==64 else None
    return token

def family_cookie(token):
    return 'ujima_family='+token+'; Path=/; Secure; HttpOnly; SameSite=Strict'

def owner_key(token):
    return hashlib.sha256(token.encode()).hexdigest()

def booking_db():
    c=sqlite3.connect('/tmp/ujima-fictional-reservations.sqlite',timeout=5)
    c.execute('create table if not exists slots(slot text primary key, ref text unique)')
    c.execute('create table if not exists booking_owners(ref text primary key, owner text, booked text default current_timestamp)')
    return c

def import_bookings(c, headers, log):
    token=identity(headers)
    if not token:return
    with booking_db() as public:
        rows=public.execute('select s.ref,s.slot,o.booked from slots s join booking_owners o on s.ref=o.ref where o.owner=?',(owner_key(token),)).fetchall()
    for ref,slot,stamp in rows:
        if c.execute("insert or ignore into visits(ref,slot,worker) values(?,?,NULL)",(ref,slot)).rowcount:
            c.execute("insert into events(actor,action,target,detail,stamp) values(?,?,?,?,?)",('Family demo','Booked practice appointment',ref,slot+' Eastern · awaiting Intake assignment',stamp))
