import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pyperclip
import requests


# ==========================================
# Defaults - edit to match your account
# ==========================================
DEFAULT_RIOT_NAME = "リターン0"   # in-game name, without #
DEFAULT_RIOT_TAG = "2258"        # tag, without #
FALLBACK_REGION = "eu"           # used only if region auto-detection fails
REPORTS_DIR = Path("match_reports")

VALID_REGIONS = {"eu", "na", "ap", "kr", "latam", "br"}

# Phase boundaries in seconds (time since the round-time clock started)
EARLY_MAX_S = 25.0
MID_MAX_S = 65.0


def load_env_key(env_path: Path = Path(".env")) -> str:
    """Reads HENRIK_API_KEY from environment variables first, then from a .env file."""
    env_val = os.getenv("HENRIK_API_KEY", "").strip()
    if env_val:
        return env_val

    candidate_paths = [env_path, Path(__file__).resolve().parent / ".env"]
    for path in candidate_paths:
        if path.is_file():
            for raw_line in path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                if key.strip() == "HENRIK_API_KEY":
                    return val.strip().strip('"').strip("'")
    return ""


HENRIK_API_KEY = load_env_key()


def get_headers() -> dict[str, str]:
    headers = {"Accept": "application/json"}
    if HENRIK_API_KEY:
        headers["Authorization"] = HENRIK_API_KEY
    return headers


def fetch_json(url: str, params: dict[str, Any] | None = None) -> Any:
    response = requests.get(url, headers=get_headers(), params=params, timeout=20)
    if response.status_code == 401:
        raise RuntimeError(
            "401 Unauthorized: the HenrikDev API requires a valid key in HENRIK_API_KEY "
            "(via environment variable or .env file)."
        )
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != 200:
        raise RuntimeError(f"API Error ({payload.get('status')}): {payload.get('message', 'Unknown error')}")
    return payload["data"]


def detect_region(riot_name: str, riot_tag: str, fallback: str = FALLBACK_REGION) -> str:
    """Tries to detect the account region via the API; falls back (and says so) on failure."""
    account_url = f"https://api.henrikdev.xyz/valorant/v1/account/{riot_name}/{riot_tag}"
    try:
        data = fetch_json(account_url)
        if isinstance(data, dict):
            detected = (data.get("region") or "").strip().lower()
            if detected in VALID_REGIONS:
                return detected
            print(f"Warning: API returned unrecognized region {detected!r}; using fallback {fallback.upper()}.")
        else:
            print(f"Warning: unexpected account response; using fallback region {fallback.upper()}.")
    except Exception as exc:
        print(f"Warning: region detection failed ({exc}); using fallback region {fallback.upper()}.")

    return fallback


def infer_agent_role(agent_name: str) -> tuple[str, str]:
    agent = (agent_name or "").strip().lower()

    duelists = {"jett", "reyna", "raze", "phoenix", "yoru", "neon", "iso", "waylay"}
    initiators = {"sova", "breach", "skye", "kayo", "fade", "gekko", "tejo"}
    controllers = {"brimstone", "viper", "omen", "astra", "harbor", "clove"}
    sentinels = {"killjoy", "cypher", "sage", "chamber", "deadlock", "vyse"}

    if agent in duelists:
        return (
            "Duelist",
            "Space creation, entry timing, trading, and survival after first contact",
        )
    if agent in initiators:
        return (
            "Initiator",
            "Info gathering, timing utility with entry pushes, and post-plant support",
        )
    if agent in controllers:
        return (
            "Controller",
            "Smoke timings, map control, staying alive for late-round utility, and post-plant play",
        )
    if agent in sentinels:
        return (
            "Sentinel",
            "Flank watch, site anchoring/retake discipline, positioning safety, and utility value",
        )

    return (
        "Flex / General",
        "Positioning discipline, trade efficiency, economy awareness, and round impact",
    )


def find_target_player(match_data: dict[str, Any], name: str, tag: str) -> dict[str, Any]:
    players = match_data.get("players", {}).get("all_players", [])
    target_n = name.strip().lower()
    target_t = tag.strip().lower()

    for p in players:
        if p.get("name", "").lower() == target_n and p.get("tag", "").lower() == target_t:
            return p

    # Fallback: match by name only in case the tag changed
    for p in players:
        if p.get("name", "").lower() == target_n:
            return p

    raise ValueError(f"Player {name}#{tag} was not found in the match data.")


def extract_kill_seconds(ev: dict[str, Any]) -> float | None:
    """Returns the kill time within the round in seconds, or None if it is unknown.

    HenrikDev v3 reports `kill_time_in_round` in milliseconds, so the value is always
    divided by 1000 (no guessing based on magnitude). A missing, non-numeric, or
    non-positive value means "unknown" and must NOT be treated as 0.0 seconds.
    """
    for key in ("kill_time_in_round", "time_in_round_in_ms"):
        raw = ev.get(key)
        if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw > 0:
            return round(raw / 1000.0, 1)
    return None


def _sort_key(ev: dict[str, Any]) -> tuple[bool, float]:
    sec = extract_kill_seconds(ev)
    # Unknown times go last; sorted() is stable so API order is kept among equals.
    return (sec is None, sec if sec is not None else 0.0)


def group_kills_by_round(kills_list: list[dict[str, Any]], total_rounds: int) -> tuple[dict[int, list[dict[str, Any]]], str]:
    """Groups kills by 0-based round index and reports which indexing the API used.

    Returns (kills_by_zero_based_round, indexing_label).
    """
    raw_groups: dict[int, list[dict[str, Any]]] = {}
    for k in kills_list:
        r_num = k.get("round")
        if isinstance(r_num, int) and not isinstance(r_num, bool):
            raw_groups.setdefault(r_num, []).append(k)

    if not raw_groups:
        return {}, "no_kills"

    if 0 in raw_groups:
        return raw_groups, "zero_based"
    if min(raw_groups) >= 1 and max(raw_groups) == total_rounds:
        return {k - 1: v for k, v in raw_groups.items()}, "one_based"

    # Ambiguous: assume zero-based (HenrikDev v3 behavior) but flag it.
    return raw_groups, "assumed_zero_based"


def summarize_rounds(match_data: dict[str, Any], player_puuid: str, player_team: str) -> dict[str, Any]:
    rounds = match_data.get("rounds", [])
    kills_list = match_data.get("kills", [])

    total_rounds = len(rounds)
    rounds_won = 0
    rounds_lost = 0

    first_bloods = 0
    first_deaths = 0
    deaths_by_phase = {"early_0_25s": 0, "mid_25_65s": 0, "late_65s_plus": 0}
    unknown_time_deaths = 0
    death_locations: list[str] = []
    weapons_used_for_kills: dict[str, int] = {}
    round_highlights: list[str] = []
    known_death_times: list[float] = []

    kills_by_round, indexing = group_kills_by_round(kills_list, total_rounds)

    for r_idx, r_data in enumerate(rounds):  # 0-based, matches kills_by_round keys
        round_label = r_idx + 1  # human-friendly display only

        won_this_round = (r_data.get("winning_team") == player_team)
        if won_this_round:
            rounds_won += 1
        else:
            rounds_lost += 1

        r_kills_sorted = sorted(kills_by_round.get(r_idx, []), key=_sort_key)

        first_event_handled = False
        player_round_kills = 0
        player_died_in_round = False
        death_sec_display: float | None = None

        for ev in r_kills_sorted:
            killer_puuid = ev.get("killer_puuid")
            victim_puuid = ev.get("victim_puuid")
            sec = extract_kill_seconds(ev)

            if not first_event_handled and (killer_puuid or victim_puuid):
                first_event_handled = True
                if killer_puuid == player_puuid:
                    first_bloods += 1
                elif victim_puuid == player_puuid:
                    first_deaths += 1

            if killer_puuid == player_puuid:
                player_round_kills += 1
                weapon = (
                    ev.get("damage_weapon_name")
                    or (ev.get("damage_weapon_assets") or {}).get("display_name")
                    or "Unknown"
                )
                weapons_used_for_kills[weapon] = weapons_used_for_kills.get(weapon, 0) + 1

            if victim_puuid == player_puuid and not player_died_in_round:
                player_died_in_round = True
                death_sec_display = sec

                if sec is None:
                    unknown_time_deaths += 1
                else:
                    known_death_times.append(sec)
                    if sec < EARLY_MAX_S:
                        deaths_by_phase["early_0_25s"] += 1
                    elif sec < MID_MAX_S:
                        deaths_by_phase["mid_25_65s"] += 1
                    else:
                        deaths_by_phase["late_65s_plus"] += 1

                loc = ev.get("victim_death_location")
                if isinstance(loc, dict) and "x" in loc and "y" in loc:
                    death_locations.append(f"({loc['x']}, {loc['y']})")

        if player_round_kills >= 3 or (not won_this_round and first_event_handled and player_died_in_round):
            outcome_str = "W" if won_this_round else "L"
            if not player_died_in_round:
                death_info = " | Survived"
            elif death_sec_display is None:
                death_info = " | Died (time unknown)"
            else:
                death_info = f" | Died@{death_sec_display}s"
            round_highlights.append(f"R{round_label} [{outcome_str}]: {player_round_kills}K{death_info}")

    known_death_times.sort()
    timing_diagnostics = {
        "round_indexing_detected": indexing,
        "deaths_with_known_time": len(known_death_times),
        "deaths_with_unknown_time": unknown_time_deaths,
        "earliest_death_s": known_death_times[0] if known_death_times else None,
        "median_death_s": known_death_times[len(known_death_times) // 2] if known_death_times else None,
        "latest_death_s": known_death_times[-1] if known_death_times else None,
    }

    return {
        "total_rounds": total_rounds,
        "rounds_won": rounds_won,
        "rounds_lost": rounds_lost,
        "first_bloods": first_bloods,
        "first_deaths": first_deaths,
        "deaths_by_phase": deaths_by_phase,
        "unknown_time_deaths": unknown_time_deaths,
        "timing_diagnostics": timing_diagnostics,
        "death_coords_sample": death_locations[:8],
        "weapons_used_for_kills": weapons_used_for_kills,
        "round_highlights": round_highlights[:12],
    }


def build_score(match_data: dict[str, Any], player_team: str) -> str:
    """Score from the player's team perspective (own team first)."""
    teams = match_data.get("teams", {})
    own = teams.get((player_team or "").lower(), {}).get("rounds_won", "?")
    opp_key = "blue" if (player_team or "").lower() == "red" else "red"
    opp = teams.get(opp_key, {}).get("rounds_won", "?")
    return f"{own}-{opp}"


def build_coach_payload(match_data: dict[str, Any], player: dict[str, Any], mmr_info: dict[str, Any] | None) -> str:
    meta = match_data.get("metadata", {})
    stats = player.get("stats", {})
    damage = player.get("damage_made", 0)
    rounds_played = max(meta.get("rounds_played", 1), 1)

    kills = stats.get("kills", 0)
    deaths = stats.get("deaths", 0)
    assists = stats.get("assists", 0)
    headshots = stats.get("headshots", 0)
    bodyshots = stats.get("bodyshots", 0)
    legshots = stats.get("legshots", 0)
    total_shots = max(headshots + bodyshots + legshots, 1)

    hs_pct = round((headshots / total_shots) * 100, 1)
    kd = round(kills / max(deaths, 1), 2)
    acs = round(stats.get("score", 0) / rounds_played, 1)
    adr = round(damage / rounds_played, 1)

    actual_agent = player.get("character") or "Unknown"
    agent_role, role_focus = infer_agent_role(actual_agent)

    puuid = player.get("puuid", "")
    team = player.get("team", "Red")
    round_summary = summarize_rounds(match_data, puuid, team)

    rank_str = "Unknown"
    rr_str = "N/A"
    if mmr_info:
        rank_str = mmr_info.get("currenttierpatched", rank_str)
        rr_str = str(mmr_info.get("ranking_in_tier", rr_str))

    payload = {
        "coach_context": {
            "role": "Valorant Tactical & Behavioral Coach",
            "agent_played": actual_agent,
            "agent_role_class": agent_role,
            "role_focus": role_focus,
            "current_rank": rank_str,
            "rr_in_tier": rr_str,
            "goal": "Improve decision-making, consistency, and team coordination",
        },
        "match_overview": {
            "match_id": meta.get("matchid"),
            "map": meta.get("map"),
            "mode": meta.get("mode"),
            "region": meta.get("region"),
            "score_player_team_first": build_score(match_data, team),
            "played_at_utc": meta.get("game_start_patched"),
        },
        "player_performance": {
            "riot_id": f"{player.get('name')}#{player.get('tag')}",
            "agent_played": actual_agent,
            "agent_role_class": agent_role,
            "team": team,
            "k_d_a": f"{kills}/{deaths}/{assists}",
            "kd": kd,
            "acs": acs,
            "adr": adr,
            "hs_pct_from_shots": hs_pct,
        },
        "round_by_round_patterns": round_summary,
    }

    return json.dumps(payload, indent=2, ensure_ascii=False)


def resolve_target_identity() -> tuple[str, str]:
    if len(sys.argv) >= 3:
        return sys.argv[1].strip(), sys.argv[2].strip()
    return DEFAULT_RIOT_NAME.strip(), DEFAULT_RIOT_TAG.strip()


def main() -> None:
    riot_name, riot_tag = resolve_target_identity()

    if not riot_name or not riot_tag or riot_name == "YourName" or riot_tag == "YourTag":
        print("Note: edit DEFAULT_RIOT_NAME and DEFAULT_RIOT_TAG in the script, or pass them as arguments:")
        print("python functions.py RiotName RiotTag")
        return

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    region = detect_region(riot_name, riot_tag)
    print(f"Region: {region.upper()}")

    matches_url = f"https://api.henrikdev.xyz/valorant/v3/matches/{region}/{riot_name}/{riot_tag}"
    mmr_url = f"https://api.henrikdev.xyz/valorant/v2/mmr/{region}/{riot_name}/{riot_tag}"

    print(f"Fetching latest match for {riot_name}#{riot_tag}...")
    matches_data = fetch_json(matches_url, params={"size": 1})
    if not matches_data:
        raise RuntimeError("No matches were returned for this account.")

    latest_match = matches_data[0]
    player = find_target_player(latest_match, riot_name, riot_tag)

    mmr_data = None
    try:
        mmr_data = fetch_json(mmr_url)
    except Exception as exc:
        print(f"Note: could not fetch rank/RR data ({exc}). Continuing with match analysis only.")

    coach_payload = build_coach_payload(latest_match, player, mmr_data)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    map_name = latest_match.get("metadata", {}).get("map", "unknown_map").lower().replace(" ", "_")
    safe_player = f"{player.get('name', riot_name)}_{player.get('tag', riot_tag)}".replace(" ", "_")
    report_file = REPORTS_DIR / f"{safe_player}_{map_name}_{timestamp}.json"
    report_file.write_text(coach_payload, encoding="utf-8")

    try:
        pyperclip.copy(coach_payload)
        clipboard_status = "Report copied to clipboard (ready for Ctrl + V)."
    except Exception as exc:
        clipboard_status = f"Could not copy to clipboard ({exc}); use the saved file instead."

    print("\n" + "=" * 55)
    print(f"Player: {player.get('name')}#{player.get('tag')} ({region.upper()})")
    print(f"Map: {latest_match.get('metadata', {}).get('map')} | Agent: {player.get('character')}")
    print(f"Report file: {report_file}")
    print(clipboard_status)
    print("=" * 55)


if __name__ == "__main__":
    main()
