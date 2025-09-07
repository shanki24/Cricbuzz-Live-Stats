# sql/sample_inserts.py
import sys, os, json, datetime, traceback, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db_connection import get_connection
from utils.api_handler import get_recent_matches

# ---------- Helpers ----------
def _ts_to_dt(ts):
    try:
        return datetime.datetime.fromtimestamp(int(ts)/1000)
    except Exception:
        return None

def safe_get(d, *keys):
    """Return first non-None value for a sequence of possible keys on dict d"""
    for k in keys:
        if not d:
            break
        if isinstance(k, str):
            v = d.get(k)
        else:
            # nested accessor (callable)
            try:
                v = k(d)
            except Exception:
                v = None
        if v is not None:
            return v
    return None

# ---------- Upserts ----------
def upsert_team(cur, team):
    sql = """
    INSERT INTO teams (team_id, team_name, short_name, country)
    VALUES (%s,%s,%s,%s)
    ON DUPLICATE KEY UPDATE team_name=VALUES(team_name), short_name=VALUES(short_name)
    """
    team_id = safe_get(team, 'teamId', 'id', 'team_id')
    if not team_id:
        raise KeyError("team missing id")
    cur.execute(sql, (team_id, safe_get(team, 'teamName', 'name'), safe_get(team, 'teamSName'), safe_get(team, 'country')))

def upsert_series(cur, s):
    if not s or not isinstance(s, dict):
        raise ValueError("invalid series")
    series_id = safe_get(s, 'seriesId', 'id', lambda x: (x.get('series') or {}).get('seriesId'))
    if not series_id:
        raise KeyError("no series id")
    series_name = safe_get(s, 'seriesName', 'name', lambda x: (x.get('series') or {}).get('seriesName'))
    match_type = safe_get(s, 'matchType', lambda x: (x.get('series') or {}).get('matchType'))
    start_dt = _ts_to_dt(safe_get(s, 'seriesStartDt', 'startDate', lambda x: (x.get('series') or {}).get('seriesStartDt')))
    end_dt = _ts_to_dt(safe_get(s, 'seriesEndDt', 'endDate', lambda x: (x.get('series') or {}).get('seriesEndDt')))
    sql = """
    INSERT INTO series (series_id, series_name, match_type, start_date, end_date)
    VALUES (%s,%s,%s,%s,%s)
    ON DUPLICATE KEY UPDATE series_name=VALUES(series_name), match_type=VALUES(match_type), start_date=VALUES(start_date), end_date=VALUES(end_date)
    """
    cur.execute(sql, (series_id, series_name, match_type, start_dt, end_dt))

def upsert_match(cur, m):
    mi = m.get('matchInfo') or (m.get('match') or {}).get('matchInfo') or m
    if not isinstance(mi, dict):
        mi = m
    sql = """
    INSERT INTO matches (match_id, series_id, match_desc, match_format, start_date, end_date, state, status, team1_id, team2_id, venue_id, curr_bat_team_id)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    ON DUPLICATE KEY UPDATE match_desc=VALUES(match_desc), state=VALUES(state), status=VALUES(status)
    """
    start = _ts_to_dt(safe_get(mi, 'startDate', 'start_date'))
    end = _ts_to_dt(safe_get(mi, 'endDate', 'end_date'))
    team1_id = safe_get(mi.get('team1') if isinstance(mi,dict) else None, 'teamId', 'id') if isinstance(mi, dict) else None
    team2_id = safe_get(mi.get('team2') if isinstance(mi,dict) else None, 'teamId', 'id') if isinstance(mi, dict) else None
    # venue id may be under 'venue', 'venueInfo', 'venueInfo.id', 'venue_id', 'venueInfoId'
    venue_obj = safe_get(mi, 'venue', 'venueInfo', 'ground', 'venueInfo') or {}
    venue_id = None
    if isinstance(venue_obj, dict):
        venue_id = safe_get(venue_obj, 'id', 'venueId', 'groundId')
    cur.execute(sql, (
        safe_get(mi, 'matchId', 'id'),
        safe_get(mi, 'seriesId', lambda x: mi.get('seriesId') or m.get('seriesId') or (m.get('series') or {}).get('seriesId')),
        safe_get(mi, 'matchDesc', 'description', 'title'),
        safe_get(mi, 'matchFormat', 'format'),
        start, end,
        safe_get(mi, 'stateTitle', 'state'),
        safe_get(mi, 'status', 'matchStatus'),
        team1_id, team2_id,
        venue_id,
        safe_get(mi, 'currBatTeamId', 'currentBattingTeamId')
    ))

# ---------- Venue normalization & upsert ----------
def upsert_venue(cur, venue_obj):
    """
    Accepts many shapes: {'id':..,'ground':..,'city':..}, or {'venueInfo':{...}}, or {'venue':{...}}.
    Returns True if inserted, False if skipped.
    """
    if not venue_obj or not isinstance(venue_obj, dict):
        return False

    # If the provided object is a wrapper containing actual venue, unwrap common keys
    if 'venueInfo' in venue_obj and isinstance(venue_obj['venueInfo'], dict):
        venue = venue_obj['venueInfo']
    elif 'venue' in venue_obj and isinstance(venue_obj['venue'], dict):
        venue = venue_obj['venue']
    else:
        venue = venue_obj

    # candidate id keys (observed in files: 'id', sometimes 'venueId', sometimes under 'venueInfo')
    venue_id = safe_get(venue, 'id', 'venueId', 'groundId', 'venue_id')
    # If no numeric id but 'imageId' exists sometimes that is not a primary id, skip
    if not venue_id:
        # But some payloads only give 'ground' and no id: skip (can't maintain uniqueness)
        print("VENUE: skipped - no id. payload keys:", list(venue.keys()))
        return False

    # name fields: 'name' is not always present; 'ground' is often used in these payloads
    venue_name = safe_get(venue, 'name', 'venueName', 'ground', 'groundName')
    city = safe_get(venue, 'city', 'cityName', 'location')
    country = safe_get(venue, 'country', 'countryName')
    capacity_raw = safe_get(venue, 'capacity', 'capacityDisplay')
    capacity = None
    if capacity_raw:
        try:
            if isinstance(capacity_raw, str):
                capacity = int(re.sub(r'[^\d]', '', capacity_raw)) if re.sub(r'[^\d]', '', capacity_raw) else None
            elif isinstance(capacity_raw, (int, float)):
                capacity = int(capacity_raw)
        except Exception:
            capacity = None

    # Insert/upsert
    sql = """
    INSERT INTO venues (venue_id, venue_name, city, country, capacity)
    VALUES (%s,%s,%s,%s,%s)
    ON DUPLICATE KEY UPDATE venue_name=VALUES(venue_name), city=VALUES(city), country=VALUES(country), capacity=VALUES(capacity)
    """
    try:
        cur.execute(sql, (venue_id, venue_name, city, country, capacity))
        print(f"VENUE: upserted id={venue_id} name={venue_name} city={city}")
        return True
    except Exception as e:
        print("VENUE: SQL error inserting id", venue_id, "error:", e)
        print(traceback.format_exc())
        return False

# ---------- Stats insertion (best-effort) ----------
def upsert_stats_from_match(cur, m):
    """
    Best-effort extraction from match['matchScore'] and nested innings
    and small player-stat dictionaries if present.
    Inserts into stats(player_id, match_id, stat_type, stat_value, season, match_type, last_updated)
    Returns number of rows inserted (approx).
    """
    mi = m.get('matchInfo') or (m.get('match') or {}).get('matchInfo') or m
    match_id = safe_get(mi, 'matchId', 'id', lambda x: x.get('matchId'))
    if not match_id:
        return 0

    inserted = 0
    # 1) try matchScore -> team1Score/team2Score -> innings -> individual batting/bowling objects
    match_score = m.get('matchScore') or m.get('matchScoreMap') or {}
    if match_score and isinstance(match_score, dict):
        for team_side in ('team1Score','team2Score','team1','team2'):
            side = match_score.get(team_side)
            if not side:
                continue
            # many shapes — look for 'inngs1' or 'innings' lists/dicts
            for key, val in (side.items() if isinstance(side, dict) else []):
                # val may be dict of innings
                if isinstance(val, dict):
                    # possible fields runs/wickets/overs
                    for field in ('runs','wickets','overs','runsStr','oversStr'):
                        if field in val:
                            # insert a synthetic stat row per team innings (no player_id)
                            try:
                                cur.execute("""INSERT INTO stats (player_id, match_id, stat_type, stat_value, season, match_type, last_updated)
                                               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                                            (None, match_id, f"{team_side}.{key}.{field}", str(val.get(field)), None, None, datetime.datetime.utcnow()))
                                inserted += 1
                            except Exception:
                                pass

    # 2) try to find any 'players' or 'playerStats' objects in match and insert small key-value pairs
    possible_players_locations = [m.get('players'), m.get('playerStats'), (m.get('match') or {}).get('players')]
    for loc in possible_players_locations:
        if not loc:
            continue
        if isinstance(loc, dict):
            for pid, pdata in loc.items():
                if not isinstance(pdata, dict):
                    continue
                # try to find numeric/stat fields
                for k, v in pdata.items():
                    if k in ('name','playerName'):
                        continue
                    if v is None:
                        continue
                    if isinstance(v, (int, float, str)):
                        sval = str(v)
                        if len(sval) > 400: continue
                        try:
                            cur.execute("""INSERT INTO stats (player_id, match_id, stat_type, stat_value, season, match_type, last_updated)
                                           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                                        (pid, match_id, k, sval, None, None, datetime.datetime.utcnow()))
                            inserted += 1
                        except Exception:
                            pass
        elif isinstance(loc, list):
            for item in loc:
                if not isinstance(item, dict):
                    continue
                pid = safe_get(item, 'playerId', 'id', 'pid', (lambda x: (x.get('player') or {}).get('id') if isinstance(x.get('player'), dict) else None))
                if not pid:
                    continue
                for k, v in item.items():
                    if k in ('player','name','playerName'): continue
                    if v is None: continue
                    if isinstance(v, (int, float, str)):
                        sval = str(v)
                        if len(sval) > 400: continue
                        try:
                            cur.execute("""INSERT INTO stats (player_id, match_id, stat_type, stat_value, season, match_type, last_updated)
                                           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                                        (pid, match_id, k, sval, None, None, datetime.datetime.utcnow()))
                            inserted += 1
                        except Exception:
                            pass

    return inserted

# ---------- Ad wrapper detector ----------
def is_ad_wrapper(obj):
    if not isinstance(obj, dict):
        return True
    if 'ad' in obj:
        return True
    ad_like_keys = {'ad','ads','nativeAd','sponsored','layout','position','impression'}
    if set(obj.keys()) & ad_like_keys:
        if 'matches' in obj or 'seriesId' in obj or 'series' in obj:
            return False
        return True
    return False

# ---------- Main ingestion ----------
def ingest_recent_matches():
    data = get_recent_matches()
    conn = get_connection()
    cur = conn.cursor()
    total_venues = 0
    total_stats = 0
    total_matches = 0
    try:
        for tmatch in data.get('typeMatches', []):
            for sm in tmatch.get('seriesMatches', []):
                series_wrapper = sm.get('seriesAdWrapper') or sm.get('series') or sm
                if is_ad_wrapper(series_wrapper):
                    print("SKIP-AD-WRAPPER. snippet:", json.dumps(series_wrapper, default=str)[:300])
                    continue

                series_obj = series_wrapper.get('series') if isinstance(series_wrapper.get('series'), dict) else series_wrapper
                try:
                    upsert_series(cur, series_obj)
                except KeyError as ke:
                    print("WARN: skipping series - no seriesId. keys:", list(series_obj.keys()) if isinstance(series_obj, dict) else type(series_obj))
                    continue
                except Exception as e:
                    print("ERROR: upsert_series failed:", e)
                    print(traceback.format_exc())
                    continue

                # find matches
                matches_list = []
                if isinstance(series_obj, dict) and 'matches' in series_obj:
                    matches_list = series_obj.get('matches') or []
                else:
                    matches_list = series_wrapper.get('matches') or series_wrapper.get('matchesList') or []

                # deeper fallback
                if not matches_list:
                    matches_list = sm.get('seriesAdWrapper', {}).get('matches') or []

                for m in matches_list:
                    # unwrap if necessary
                    if isinstance(m, dict) and 'matchInfo' not in m and 'match' in m and isinstance(m.get('match'), dict):
                        m = m.get('match')

                    mi = m.get('matchInfo') or (m.get('match') or {}) or m

                    # teams
                    for team_obj in (mi.get('team1'), mi.get('team2')):
                        if team_obj:
                            try:
                                upsert_team(cur, {
                                    'teamId': team_obj.get('teamId') or team_obj.get('id'),
                                    'teamName': team_obj.get('teamName') or team_obj.get('name'),
                                    'teamSName': team_obj.get('teamSName'),
                                    'country': team_obj.get('country')
                                })
                            except Exception as e:
                                print("TEAM upsert warning:", e)

                    # attempt to locate venue under several keys seen in your payloads:
                    venue_candidates = []
                    if isinstance(mi, dict):
                        if mi.get('venue'): venue_candidates.append(mi.get('venue'))
                        if mi.get('venueInfo'): venue_candidates.append(mi.get('venueInfo'))
                        if mi.get('venue_info'): venue_candidates.append(mi.get('venue_info'))
                        if mi.get('venueInfoMap'): venue_candidates.append(mi.get('venueInfoMap'))
                        if mi.get('venueInfo', {}).get('venue'): venue_candidates.append(mi.get('venueInfo', {}).get('venue'))
                        if mi.get('venueInfo', {}).get('ground'): venue_candidates.append(mi.get('venueInfo'))
                        if mi.get('venueInfo', {}).get('id'): venue_candidates.append(mi.get('venueInfo'))
                        if mi.get('venueInfo') and isinstance(mi.get('venueInfo'), dict): venue_candidates.append(mi.get('venueInfo'))
                        if mi.get('venueInfo') is None and mi.get('venueInfo', False) is False: pass

                    # also look on top-level match object
                    if isinstance(m, dict):
                        if m.get('venue'): venue_candidates.append(m.get('venue'))
                        if m.get('venueInfo'): venue_candidates.append(m.get('venueInfo'))
                        if m.get('venueInfo', {}).get('id'): venue_candidates.append(m.get('venueInfo'))

                    venue_inserted = False
                    for v in venue_candidates:
                        if not v or not isinstance(v, dict):
                            continue
                        ok = upsert_venue(cur, v)
                        if ok:
                            total_venues += 1
                            venue_inserted = True
                            break

                    # upsert match regardless of venue presence
                    try:
                        upsert_match(cur, m)
                        total_matches += 1
                    except Exception as e:
                        print("MATCH upsert warning:", e)
                        print(traceback.format_exc())

                    # stats
                    try:
                        got = upsert_stats_from_match(cur, m)
                        if got:
                            total_stats += got
                    except Exception as e:
                        print("STATS upsert warning:", e)
                        print(traceback.format_exc())

        conn.commit()
        print(f"INGEST COMPLETE. matches={total_matches}, venues_inserted_approx={total_venues}, stats_rows={total_stats}")
    finally:
        try:
            cur.close()
        except Exception:
            pass
        conn.close()

if __name__ == "__main__":
    ingest_recent_matches()
