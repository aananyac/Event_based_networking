# EventSocial — College DBMS Mini Project

Event-based social networking app using **Flask**, **MySQL**, and **Bootstrap 5**.

## Database Schema

| Table | Purpose |
|-------|---------|
| **USERS** | USER_ID, NAME, EMAIL, ADDRESS, AGE, BIO |
| **VENUE** | VENUE_ID, VENUE_NAME, VENUE_ADDRESS |
| **EVENTS** | EVENT_ID, EVENT_NAME, LOCATION, EVENT_TYPE, DATE, VENUE_ID |
| **ROLE** | ROLE_ID, RNAME, DESCRIPTION |
| **EVENT_PARTICIPATION** | PARTICIPATION_ID, SCORE, USER_ID, EVENT_ID, ROLE_ID, RSVP_STATUS |

RSVP statuses: **Going**, **Maybe**, **Not Going** (stored in `EVENT_PARTICIPATION.RSVP_STATUS`).

## Setup

```bash
cd /home/ananya/event_dbms
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit MySQL password
mysql -u root -p < schema.sql
python run.py
```

Visit **http://localhost:5000**

> **Note:** Re-running `schema.sql` drops and recreates all tables (sample data included).

## Features

- User signup/login (email-based, matches USERS table)
- User profiles (NAME, EMAIL, ADDRESS, AGE, BIO)
- Venue management
- Create/edit/delete events linked to venues
- RSVP via EVENT_PARTICIPATION (Going / Maybe / Not Going)
- Role selection per participation (Attendee, Organizer, Volunteer, Speaker)
- RSVP counts on event cards and detail page
- Participant list with roles on event detail page
- Event search by name, location, type

## Login

The USERS table has no password column per the DBMS schema. Login uses **email only** (suitable for college demo).

## SQL Files

- `schema.sql` — CREATE TABLE statements + seed roles/venues
- `queries.sql` — Reference queries used in Flask routes
