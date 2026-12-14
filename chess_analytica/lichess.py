import urllib.request
import json
from .profile import BaseProfile, import_json_from_url, safe_url, USER_AGENT

#lichess's names for each type of game.  Variants (chess960, crazyhouse, ...) are left out, since the rest of the library is built for regular chess
GAME_TYPES = ["ultraBullet", "bullet", "blitz", "rapid", "classical", "correspondence"]

def import_games_from_url(url: str) :
    """
    Imports a list of games from a given lichess URL.  Lichess sends games back one per line (each line is its own JSON), instead of as one big JSON, so they're read one line at a time

    Parameters
    ----------
    url : str
        the given URL to import the games from

    Returns
    -------
    list
        the games from the given URL, each one as a dict
    """
    request = urllib.request.Request(safe_url(url), headers={"User-Agent": USER_AGENT, "Accept": "application/x-ndjson"}) #asking lichess for one JSON per line
    games = []
    with urllib.request.urlopen(request, timeout=60) as response :
        for line in response :
            line = line.decode().strip()
            if (line != "") : #lichess sometimes sends empty lines to keep the connection open
                games.append(json.loads(line))
    return games

def convert_games(games: list) :
    """
    Converts games from the lichess API into the same format the chess.com API uses, so the BaseProfile class can treat them the same way.  Only the PGN and the type of game are kept

    Example:
    [{"pgn": "...", "speed": "blitz", "players": {...}, ...}] -> [{"pgn": "...", "time_class": "blitz"}]

    Parameters
    ----------
    games : list
        the games from the lichess API

    Returns
    -------
    list
        the games, in the same format as the chess.com API
    """
    converted = []
    for game in games :
        converted.append({"pgn": game["pgn"], "time_class": game["speed"]})
    return converted

class LichessProfile(BaseProfile) :
    """
    Class for a lichess profile.  This works exactly like the ChessDotComProfile class, and has all of the same attributes and methods (filter_game_type(), find_games_with_fen(), move_table(), evaluate() on its games, etc...).
    The only difference is where the data comes from: upon creation of an object, it scrapes the lichess API for the profile, stats, current games, and games of a given player instead.
    This class only handles getting the data from lichess.  Everything after that is the same for every site, so it lives in the BaseProfile class (refer to profile.py for all of the attributes and methods)

    A few things are different because lichess is different:
    - the types of games are "ultraBullet", "bullet", "blitz", "rapid", "classical" and "correspondence" (there's no "daily", lichess calls it correspondence)
    - time_length is None for every game, since lichess PGNs don't say when the game ended
    - termination is lichess's description of how the game ended (ex. "Normal" or "Time forfeit"), which doesn't include the player's name like chess.com does.  Use winner to see who won
    - variant games (chess960, crazyhouse, ...) aren't included
    - the info attribute is the profile from the lichess API, which has different info than chess.com's

    Downloading games from lichess is slower than chess.com (lichess sends about 20-30 games per second), so for players with a lot of games, using save_mode=True is recommended

    Parameters
    ----------
    username : str
        the given username of the player
    save_mode : bool
        whether to import the data from a file in the "cache" folder (True) or scrape the data from the API (False)
    """

    def retrieve_player_profile(self) :
        """
        Retrieves the player's profile from the lichess API, including their username, when they joined, how many games they've played, their ratings, etc... and returns it in an accessible JSON format

        Returns
        -------
        dict
            the player's profile (in JSON format), including all the player's basic info
        """
        url = "https://lichess.org/api/user/" + self.username
        result = import_json_from_url(url)
        return result

    def retrieve_player_stats(self) :
        """
        Retrieves the player's stats from the lichess API, and stores them in a dictionary in the same format as the ChessDotComProfile class (the rating, games won, lost and drawn, and the percentages of each, for every type of game)

        Returns
        -------
        dict
            a dictionary containing the player's stats, including ratings, percentage of games won, lost, and drawn for all game types (bullet, blitz, rapid, ...)
        """
        stats_dict = {}
        for type in GAME_TYPES :
            games_played = self.info.get("perfs", {}).get(type, {}).get("games", 0) #the profile (scraped right before this) says how many games of each type they've played
            if (games_played == 0) : #in the case the player has no games of this type, there's no need to ask lichess about it
                stats_dict[type] = self.build_stats(0, 0, 0, 0)
                continue
            url = "https://lichess.org/api/user/" + self.username + "/perf/" + type
            result = import_json_from_url(url)
            rating = round(result["perf"]["glicko"]["rating"]) #lichess ratings have decimals (ex. 1765.37 -> 1765)
            stats_dict[type] = self.build_stats(rating, result["stat"]["count"]["win"], result["stat"]["count"]["loss"], result["stat"]["count"]["draw"])
        return stats_dict

    def retrieve_current_games(self) :
        """
        Retrieves the player's current ongoing games from the lichess API

        Returns
        -------
        list
            the player's current ongoing games, in the same format as the chess.com API
        """
        url = "https://lichess.org/api/games/user/" + self.username + "?ongoing=true&finished=false&pgnInJson=true&opening=true&perfType=" + ",".join(GAME_TYPES)
        current_games = []
        for game in import_games_from_url(url) :
            if (game["status"] == "started") : #lichess sometimes sends finished games too, so we only keep the ones still being played
                current_games.append(game)
        return convert_games(current_games)

    def retrieve_player_games(self) :
        """
        Retrieves all of the player's finished games from the lichess API, oldest first (the same order as chess.com)

        Returns
        -------
        list
            the player's finished games, in the same format as the chess.com API
        """
        url = "https://lichess.org/api/games/user/" + self.username + "?sort=dateAsc&pgnInJson=true&opening=true&perfType=" + ",".join(GAME_TYPES)
        return convert_games(import_games_from_url(url))

    def cache_path(self) :
        """
        Returns where the player's save file goes in the "cache" folder (ex. cache/lichess_aronfrish.json).  This starts with "lichess_" so it doesn't mix with a chess.com player who has the same username
        """
        return "cache/lichess_" + self.username + ".json"
