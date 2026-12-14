import unittest
import os
import tempfile
from unittest.mock import patch
import chess_analytica
from chess_analytica import Board, BaseProfile, ChessDotComProfile, LichessProfile, Profile, ChessDotCom
from chess_analytica.profile import sort_moves_and_frequencies, simplify_opening_name
from chess_analytica.lichess import convert_games

#a few made up games, so these tests don't need the internet and the answers never change
def make_pgn(white, black, result, moves, time_control="600", opening=None) :
    pgn = '[White "' + white + '"]\n[Black "' + black + '"]\n[Result "' + result + '"]\n[TimeControl "' + time_control + '"]\n'
    if (opening != None) :
        pgn += '[Opening "' + opening + '"]\n'
    return pgn + "\n" + moves + " " + result

FOUR_KNIGHTS = "r1bqkb1r/pppp1ppp/2n2n2/4p3/4P3/2N2N2/PPPP1PPP/R1BQKB1R" #after 1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6

GAMES = [
    {"pgn": make_pgn("AronFrish", "opponent1", "1-0", "1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4", "600", "Four Knights Game: Scotch Variation"), "time_class": "rapid", "rules": "chess"},
    {"pgn": make_pgn("aronfrish", "opponent2", "0-1", "1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. Bb5", "180+2", "Four Knights Game: Spanish Variation"), "time_class": "blitz", "rules": "chess"},
    {"pgn": make_pgn("aronfrish", "opponent3", "1/2-1/2", "1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6 4. d4", "45+45", "Four Knights Game: Scotch Variation"), "time_class": "rapid", "rules": "chess"},
    {"pgn": make_pgn("opponent4", "ARONFRISH", "1-0", "1. e4 e5 2. Nf3 Nc6 3. Nc3 Nf6", "60", "Four Knights Game"), "time_class": "bullet", "rules": "chess"}, #the FEN is the very last position of this game
    {"pgn": make_pgn("opponent5", "aronfrish", "0-1", "1. d4 d5 2. c4", "600", "Queen's Gambit"), "time_class": "rapid", "rules": "chess"},
    {"pgn": '[Variant "Bughouse"]\n\n1. e4 e5 *', "time_class": "blitz", "rules": "bughouse"}, #the chess library can't even read bughouse, so this would crash if it wasn't skipped
    {"pgn": '[Variant "Chess960"]\n\n1. e4 e5 *', "time_class": "blitz", "rules": "chess960"},
    {"time_class": "rapid", "rules": "chess"}, #a game with no PGN
]

class FakeProfile(BaseProfile) :
    """
    A profile that gets its games from the list above instead of a real site, to test everything in BaseProfile
    """
    def retrieve_player_profile(self) :
        return {"username": self.username}

    def retrieve_player_stats(self) :
        return {"rapid": self.build_stats(1200, 2, 1, 1)}

    def retrieve_current_games(self) :
        return [{"pgn": make_pgn("aronfrish", "opponent6", "*", "1. e4"), "time_class": "daily", "rules": "chess"}]

    def retrieve_player_games(self) :
        return GAMES

    def cache_path(self) :
        return "cache/fake_" + self.username + ".json"


class ProfileTesting(unittest.TestCase):

    def setUp(self):
        self.profile = FakeProfile("aronfrish")

    def test_variants_and_missing_pgns_are_skipped(self) :
        self.assertEqual(len(self.profile.games), 5) #8 games, minus bughouse, chess960 and the one with no PGN
        self.assertEqual(len(self.profile.current_games), 1)

    def test_usernames_are_not_case_sensitive(self) :
        self.assertEqual(len(self.profile.white_games), 3) #AronFrish and aronfrish are both the player
        self.assertEqual(len(self.profile.black_games), 2) #ARONFRISH too
        self.assertTrue(self.profile.is_player("ARONFRISH"))
        self.assertFalse(self.profile.is_player(None))

    def test_filter_game_type(self) :
        self.profile.filter_game_type("rapid")
        self.assertEqual(len(self.profile.games), 3)
        self.assertEqual(len(self.profile.white_games) + len(self.profile.black_games), 3)
        self.profile.filter_game_type("Rapid") #capitals shouldn't matter
        self.assertEqual(len(self.profile.games), 3)
        self.profile.filter_game_type("180+2") #a time control
        self.assertEqual(len(self.profile.games), 1)
        self.profile.filter_game_type("45+45") #a time control with no 0 in it (this used to be mistaken for a type of game, and found nothing)
        self.assertEqual(len(self.profile.games), 1)
        self.profile.filter_game_type(600) #a number instead of a string
        self.assertEqual(len(self.profile.games), 2)
        self.profile.filter_game_type(" blitz ") #extra spaces
        self.assertEqual(len(self.profile.games), 1)
        self.profile.filter_game_type("not a type")
        self.assertEqual(len(self.profile.games), 0)
        self.profile.filter_game_type("all")
        self.assertEqual(len(self.profile.games), 5)

    def test_filter_all_is_a_copy(self) :
        self.profile.games.pop() #changing the games list shouldn't change the player's actual games
        self.profile.filter_game_type("all")
        self.assertEqual(len(self.profile.games), 5)

    def test_find_games_with_fen(self) :
        self.assertEqual(len(self.profile.find_games_with_fen(FOUR_KNIGHTS)), 4)
        self.assertEqual(len(self.profile.find_games_with_fen_and_color(FOUR_KNIGHTS, True)), 3)
        self.assertEqual(len(self.profile.find_games_with_fen_and_color(FOUR_KNIGHTS, False)), 1)

    def test_find_moves_after_fen(self) :
        self.assertEqual(self.profile.find_moves_after_fen(FOUR_KNIGHTS, True), (["d2d4", "f1b5"], [2, 1]))
        self.assertEqual(self.profile.find_moves_after_fen(FOUR_KNIGHTS + " w KQkq - 4 4", True), (["d2d4", "f1b5"], [2, 1])) #the whole FEN works too
        self.assertEqual(self.profile.find_moves_after_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR", True), (["e2e4"], [3])) #the starting position, so this is the player's first move as white
        self.assertEqual(self.profile.find_moves_after_fen(FOUR_KNIGHTS, False), ([], [])) #the only black game ends right at the FEN, so there's no next move (this used to crash)

    def test_move_table_and_most_common_move(self) :
        self.assertEqual(self.profile.move_table(FOUR_KNIGHTS, True), "d2d4: 2\nf1b5: 1")
        self.assertEqual(self.profile.most_common_move(FOUR_KNIGHTS, True), "d2d4")
        self.assertEqual(self.profile.most_common_move(FOUR_KNIGHTS, False), "No games found with FEN: " + FOUR_KNIGHTS)
        self.assertEqual(self.profile.move_table("", True), "No games found with FEN: ") #an empty FEN shouldn't crash

    def test_find_games_with_opening(self) :
        self.assertEqual(len(self.profile.find_games_with_opening("Four Knights Game")), 4)
        self.assertEqual(len(self.profile.find_games_with_opening("four knights game scotch")), 2) #lichess writes "Four Knights Game: Scotch Variation", the colon shouldn't matter
        self.assertEqual(len(self.profile.find_games_with_opening("queens gambit")), 1) #the apostrophe shouldn't matter
        self.assertEqual(len(self.profile.find_games_with_opening("Sicilian")), 0)

    def test_stats(self) :
        self.assertEqual(self.profile.stats["rapid"], {"rating": 1200, "won": 2, "lost": 1, "drawn": 1, "played": 4, "pct-won": 50.0, "pct-lost": 25.0, "pct-drawn": 25.0})
        self.assertEqual(self.profile.build_stats(0, 0, 0, 0)["pct-won"], 0) #no games shouldn't divide by 0
        self.assertEqual(self.profile.calc_pct(2, 5), 40.0)

    def test_cache(self) :
        old_folder = os.getcwd()
        with tempfile.TemporaryDirectory() as folder :
            os.chdir(folder) #working in a temp folder, so this test can't touch any real cache files
            try :
                first = FakeProfile("aronfrish", True) #no cache file yet, so this "scrapes" and saves it
                self.assertTrue(os.path.exists("cache/fake_aronfrish.json"))
                with patch.object(FakeProfile, "retrieve_player_games", side_effect=Exception("should have loaded from the cache")) :
                    second = FakeProfile("aronfrish", True) #this time it has to load from the cache, since scraping would raise an exception
                self.assertEqual(len(second.games), len(first.games))
                self.assertEqual(second.stats, first.stats)
                self.assertEqual(second.info, first.info)
            finally :
                os.chdir(old_folder)

    def test_broken_cache_file(self) :
        old_folder = os.getcwd()
        with tempfile.TemporaryDirectory() as folder :
            os.chdir(folder)
            try :
                os.mkdir("cache")
                for broken in ["", '{"username": "aronfrish"}\n{"rapid"'] : #an empty file, and a file that was only half saved
                    f = open("cache/fake_aronfrish.json", "w")
                    f.write(broken)
                    f.close()
                    profile = FakeProfile("aronfrish", True) #should scrape again instead of crashing
                    self.assertEqual(len(profile.games), 5)
                second = FakeProfile("aronfrish", True) #and the broken file was saved over with a good one
                self.assertEqual(len(second.games), 5)
            finally :
                os.chdir(old_folder)


class StructureTesting(unittest.TestCase):

    def test_base_profile_cant_be_used_directly(self) :
        self.assertRaises(NotImplementedError, BaseProfile, "aronfrish")

    def test_both_sites_share_the_same_analysis(self) :
        self.assertTrue(issubclass(ChessDotComProfile, BaseProfile))
        self.assertTrue(issubclass(LichessProfile, BaseProfile))
        self.assertFalse(issubclass(LichessProfile, ChessDotComProfile)) #lichess isn't built on top of chess.com

    def test_old_names_still_work(self) :
        #code written for older versions uses Profile, ChessDotCom.Profile and the Board/ChessDotCom files with capitals
        self.assertIs(Profile, ChessDotComProfile)
        self.assertIs(ChessDotCom.Profile, ChessDotComProfile)
        from chess_analytica.ChessDotCom import Profile as OldProfile
        from chess_analytica.Board import calculate_time_length
        self.assertIs(OldProfile, ChessDotComProfile)
        self.assertIs(chess_analytica.Board, Board)
        self.assertIs(ChessDotCom.sort_moves_and_frequencies, sort_moves_and_frequencies)


class ChessDotComOfflineTesting(unittest.TestCase):
    """
    Tests for the chess.com code, using made up API answers instead of the real API
    """

    def fake_api(self, url) :
        if (url.endswith("/stats")) :
            return {"chess_rapid": {"last": {"rating": 900}, "record": {"win": 3, "loss": 1, "draw": 0}}} #only rapid, no other types
        if (url.endswith("/games/archives")) :
            return {"archives": ["https://api.chess.com/pub/player/aronfrish/games/2023/05"]}
        if (url.endswith("/games/2023/05")) :
            return {"games": GAMES}
        if (url.endswith("/games")) :
            return {"games": []}
        return {"username": "aronfrish"}

    def test_chess_com_profile(self) :
        with patch("chess_analytica.chessdotcom.import_json_from_url", side_effect=self.fake_api) :
            profile = ChessDotComProfile("aronfrish")
        self.assertEqual(profile.stats["rapid"]["played"], 4)
        self.assertEqual(profile.stats["daily"]["played"], 0) #types the player never played should be all 0s, not crash
        self.assertEqual(len(profile.games), 5)
        self.assertEqual(profile.cache_path(), "cache/aronfrish.json") #same place as older versions, so old save files still work


class UrlTesting(unittest.TestCase):

    def test_username_that_doesnt_exist(self) :
        self.assertRaises(ValueError, ChessDotComProfile, "thisuserdoesnotexist12345xyz") #a clear error instead of just "HTTP Error 404"
        self.assertRaises(ValueError, LichessProfile, "thisuserdoesnotexist12345xyz")

    def test_username_with_a_space(self) :
        self.assertRaises(ValueError, ChessDotComProfile, "aron frish") #used to crash with InvalidURL before even reaching chess.com


class LichessOfflineTesting(unittest.TestCase):
    """
    Tests for the lichess code, using made up API answers instead of the real API
    """

    def test_convert_games(self) :
        self.assertEqual(convert_games([{"pgn": "1. e4 *", "speed": "blitz", "status": "started", "players": {}}]), [{"pgn": "1. e4 *", "time_class": "blitz"}])

    def test_current_games_only_keeps_started_games(self) :
        games = [{"pgn": "1. e4 *", "speed": "blitz", "status": "started"}, {"pgn": "1. e4 e5 1-0", "speed": "blitz", "status": "resign"}]
        profile = LichessProfile.__new__(LichessProfile) #making the object without running the constructor, so nothing gets scraped
        profile.username = "aron"
        with patch("chess_analytica.lichess.import_games_from_url", return_value=games) :
            current = profile.retrieve_current_games()
        self.assertEqual(len(current), 1)

    def test_stats_skip_types_never_played(self) :
        profile = LichessProfile.__new__(LichessProfile) #making the object without running the constructor, so nothing gets scraped
        profile.username = "aron"
        profile.info = {"perfs": {"blitz": {"games": 6}}}
        perf = {"perf": {"glicko": {"rating": 1510.6}}, "stat": {"count": {"win": 1, "loss": 4, "draw": 1}}}
        with patch("chess_analytica.lichess.import_json_from_url", return_value=perf) as api :
            stats = profile.retrieve_player_stats()
        self.assertEqual(api.call_count, 1) #only blitz was asked about
        self.assertEqual(stats["blitz"]["rating"], 1511) #lichess ratings have decimals, so they're rounded
        self.assertEqual(stats["blitz"]["played"], 6)
        self.assertEqual(stats["classical"]["played"], 0)

if __name__ == '__main__':
    unittest.main()
